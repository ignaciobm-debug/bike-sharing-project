"""Reproducible monthly arithmetic from published tariffs (not a calculator quotation)."""
import csv
from pathlib import Path
from math import ceil
DAYS=30; CALLS=100*DAYS; APP_HOURS=30
CPU=1; RAM=1
# Assumptions with headroom relative to measured warm API (~10 ms) and batch (<1s).
JOB_SECONDS=60*DAYS; API_SECONDS=CALLS*1.0; APP_SECONDS=APP_HOURS*3600
JOB_CPU=.000018; JOB_RAM=.000002
SERVICE_CPU=.000024; SERVICE_RAM=.0000025; REQUEST_MILLION=.40
rows=[
 ('Google Cloud','Cloud Run Jobs + Scheduler',JOB_SECONDS*(CPU*JOB_CPU+RAM*JOB_RAM)+.10),
 ('Google Cloud','Cloud Run API',API_SECONDS*(CPU*SERVICE_CPU+RAM*SERVICE_RAM)+CALLS/1e6*REQUEST_MILLION),
 ('Google Cloud','Cloud Run Streamlit',APP_SECONDS*(CPU*SERVICE_CPU+RAM*SERVICE_RAM)+APP_HOURS*60/1e6*REQUEST_MILLION),
 ('AWS','Lightsail Linux 2 GB shared (batch/API/app)',12.0)]
path=Path(__file__).with_name('cloud_cost.csv')
with path.open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['provider','route','monthly_usd_before_free_tier']);w.writerows((p,r,round(c,4)) for p,r,c in rows)
for p,r,c in rows: print(f'{p} | {r} | ${c:.3f}')
print('Google total:',round(sum(c for p,r,c in rows if p=='Google Cloud'),3))
