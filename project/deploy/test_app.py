"""Verify Streamlit's displayed table and selected metric for all notebook samples."""
import datetime as dt, json
from pathlib import Path
import numpy as np
import pandas as pd
from streamlit.testing.v1 import AppTest
from deploy.serving import HERE

def main():
    exp=pd.read_csv(HERE/'expected_predictions.csv')
    keys=['prediction','planning_quantity','lower','upper']
    at=AppTest.from_file(str(HERE/'app.py'),default_timeout=30).run()
    proofs=[]
    for r in exp.to_dict('records'):
        at.date_input[0].set_value(dt.date.fromisoformat(r['date']))
        at.selectbox[0].set_value(int(r['hour']))
        at.run()
        assert not at.exception,at.exception
        table=at.dataframe[0].value
        row=table[table.hour==r['hour']].iloc[0]
        np.testing.assert_allclose(row[keys].astype(float),[r[k] for k in keys],rtol=0,atol=1e-8)
        assert bool(row.peak_alert)==r['peak_alert']
        assert at.metric[0].value==f"{r['prediction']:.0f}"
        proofs.append(dict(row))
    pd.DataFrame(proofs).to_csv(HERE/'app_proof.csv',index=False)
    print(f'Streamlit AppTest: {len(proofs)} requests matched notebook and displayed metric; no exceptions.')
if __name__=='__main__':main()
