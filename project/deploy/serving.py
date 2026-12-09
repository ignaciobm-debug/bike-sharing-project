"""One trusted prediction contract for notebook replay, batch, API and Streamlit."""
from __future__ import annotations
from pathlib import Path
from functools import lru_cache
import argparse, datetime as dt, hashlib, json, os, re, warnings
import joblib
import numpy as np
import pandas as pd
import sklearn, scipy
from threadpoolctl import threadpool_limits

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
HOURS = range(6, 24)
SCHEMA = ['hr','weekday','workingday','holiday','mnth','season','yr']

class RequestError(ValueError):
    """Invalid or unsupported request."""

@lru_cache(maxsize=1)
def resources():
    card = json.loads((HERE/'model_card.json').read_text(encoding='utf-8'))
    model_path, lookup_path = PROJECT/'model.joblib', HERE/'lookup.parquet'
    for file, key in [(model_path,'model_sha256'),(lookup_path,'lookup_sha256')]:
        if hashlib.sha256(file.read_bytes()).hexdigest() != card[key]:
            raise RuntimeError(f'Integrity check failed: {file.name}')
    actual = {'sklearn':sklearn.__version__, 'numpy':np.__version__, 'pandas':pd.__version__,
              'scipy':scipy.__version__, 'joblib':joblib.__version__}
    for name,value in actual.items():
        if card['versions'].get(name) != value:
            warnings.warn(f'{name} version differs: expected {card["versions"].get(name)}, got {value}', RuntimeWarning)
    # Only load the trusted artifact shipped with this repository, never arbitrary user paths.
    model = joblib.load(model_path)
    calendar = pd.read_parquet(lookup_path).set_index('date',verify_integrity=True)
    return model,card,calendar

def input_frame(date: str, hour: int):
    if not isinstance(date,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',date):
        raise RequestError('date must use YYYY-MM-DD')
    try:
        dt.date.fromisoformat(date)
    except ValueError as exc:
        raise RequestError('date is not a valid calendar date') from exc
    if isinstance(hour,bool) or not isinstance(hour,(int,np.integer)) or hour not in HOURS:
        raise RequestError('hour must be an integer from 6 to 23')
    _,_,calendar=resources()
    if date not in calendar.index:
        raise RequestError('date outside the historical demo (2011-01-01 to 2012-12-31)')
    return pd.DataFrame([{'hr':int(hour),**calendar.loc[date].to_dict()}],columns=SCHEMA)

def predict(date: str, hour: int) -> dict:
    frame=input_frame(date,hour)
    model,card,_=resources()
    with threadpool_limits(1):
        p=float(max(0,model.predict(frame)[0]))
    policy=card['policy']
    return {'date':date,'hour':int(hour),'prediction':p,
            'planning_quantity':int(np.ceil(max(0,p+policy['offset']))),
            'lower':float(max(0,p+policy['residual_low'])),'upper':float(max(0,p+policy['residual_high'])),
            'peak_alert':bool(p>=policy['alert_trigger'])}

def fallback(date: str, hour: int) -> float:
    x=input_frame(date,hour)
    _,card,_=resources()
    return float(card['historical_profile'].get(f'{hour}:{int(x.workingday.iloc[0])}',card['fallback_mean']))

def batch(source: Path, output: Path):
    # Reject the entire input before writing partial results.
    df=pd.read_csv(source,dtype={'date':str})
    if list(df.columns)!=['date','hour'] or df.empty:
        raise RequestError('CSV requires exactly date,hour and at least one request')
    if len(df)>10000: raise RequestError('maximum 10000 rows per batch')
    rows=[predict(r.date,r.hour) for r in df.itertuples(index=False)]
    output.parent.mkdir(parents=True,exist_ok=True)
    temp=output.with_suffix(output.suffix+'.tmp')
    pd.DataFrame(rows).to_csv(temp,index=False)
    os.replace(temp,output)
    return pd.DataFrame(rows)

def main():
    parser=argparse.ArgumentParser(description='Historical bike-demand batch')
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument('--input',type=Path)
    group.add_argument('--date')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.input:
        result=batch(args.input,args.output)
    else:
        result=pd.DataFrame([predict(args.date,h) for h in HOURS])
        args.output.parent.mkdir(parents=True,exist_ok=True)
        temp=args.output.with_suffix(args.output.suffix+'.tmp')
        result.to_csv(temp,index=False); os.replace(temp,args.output)
    print(f'Wrote {len(result)} predictions to {args.output}')

if __name__=='__main__':
    main()
