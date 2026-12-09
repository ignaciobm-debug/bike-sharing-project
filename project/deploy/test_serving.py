"""Run: python -m deploy.test_serving (from project/)."""
import os, time, json, tempfile
from pathlib import Path
import numpy as np
import pandas as pd
from fastapi.testclient import TestClient
from deploy.serving import predict, batch, HERE, resources
from deploy.api import app

def main():
    os.environ['BIKE_API_KEY']='local-test-only-not-a-real-secret'
    client=TestClient(app)
    expected=pd.read_csv(HERE/'expected_predictions.csv')
    keys=['prediction','planning_quantity','lower','upper']
    headers={'X-API-Key':os.environ['BIKE_API_KEY']}
    rows=[]; times=[]
    assert client.get('/health').status_code==200
    with tempfile.TemporaryDirectory() as t:
        t0=time.perf_counter()
        actual=batch(HERE/'sample_requests.csv',Path(t)/'output.csv')
        bt=time.perf_counter()-t0
        np.testing.assert_allclose(actual[keys],expected[keys],atol=1e-8,rtol=0)
        assert actual.peak_alert.tolist()==expected.peak_alert.tolist()
        actual.to_csv(HERE/'batch_proof.csv',index=False)
    for r in expected.to_dict('records'):
        t0=time.perf_counter()
        response=client.post('/predict',json={'date':r['date'],'hour':r['hour']},headers=headers)
        times.append(time.perf_counter()-t0)
        assert response.status_code==200,response.text
        actual=response.json()
        direct=predict(r['date'], r['hour'])
        np.testing.assert_allclose([actual[k] for k in keys],[r[k] for k in keys],atol=1e-8,rtol=0)
        assert actual['peak_alert']==r['peak_alert'] and actual==direct
        rows.append(actual)
    pd.DataFrame(rows).to_csv(HERE/'api_proof.csv',index=False)
    invalid=[('hour 25',{'date':'2012-09-24','hour':25},headers,422),
             ('hour 5',{'date':'2012-09-24','hour':5},headers,422),
             ('bad date',{'date':'2012-02-30','hour':8},headers,422),
             ('missing hour',{'date':'2012-09-24'},headers,422),
             ('unknown date',{'date':'2026-12-09','hour':8},headers,422),
             ('string hour',{'date':'2012-09-24','hour':'8'},headers,422),
             ('extra target',{'date':'2012-09-24','hour':8,'cnt':1},headers,422),
             ('wrong API key',{'date':'2012-09-24','hour':8},{'X-API-Key':'wrong'},401),
             ('missing API key',{'date':'2012-09-24','hour':8},{},401)]
    evidence=[]
    for label,request,h,code in invalid:
        response=client.post('/predict',json=request,headers=h)
        assert response.status_code==code,(label,response.text)
        evidence.append({'Case':label,'Expected':code,'Actual':response.status_code,'Response':response.json()})
    os.environ.pop('BIKE_API_KEY')
    response=client.post('/predict',json={'date':'2012-09-24','hour':8})
    assert response.status_code==503
    evidence.append({'Case':'missing server configuration','Expected':503,'Actual':503,'Response':response.json()})
    summary={'matched_requests':len(expected),'batch_seconds':bt,'api_median_seconds':float(np.median(times)),'api_max_seconds':max(times),'invalid_requests':evidence}
    (HERE/'test_evidence.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
