# Bike-sharing demand planning — deployment report
Capital Bikeshare | Assignment Brief, chapter 3 | Lesson 10

## 0. Summary
The operations supervisor reviews a system-wide historical demand forecast before the 06:00 planning meeting. Batch produces the 18-hour list; an authenticated API and Streamlit dashboard support retrospective queries.
Ridge achieved 87.25 rentals/hour MAE, 14.5% below the proxy rule but 6.5% above Part 2.
Sixteen notebook requests match all three routes; the invalid-request suite passes.
A conditional Google Cloud configuration is estimated at approximately $3.08/month before free allowances, versus $12/month for a shared AWS Lightsail instance.
Do not approve live deployment or automate the experimental buffer and alerts: historical data, inadequate coverage and false alarms require prospective validation.

## 1. Who uses it, when, and through which route
The proposed user is an operations supervisor who prioritises system-wide monitoring at 06:00 local Washington time, not an individual station dispatcher. This is a planning hypothesis from Part 2, not a confirmed company process. Batch is primary: at 05:30 the supervisor would receive a forecast for the hours 06:00 through 23:00, retaining a timestamped CSV for audit. API queries allow a future internal scheduling system to request an estimate during the day; the dashboard lets a supervisor review hours without coding. The three routes share a single function. A live scheduler, cloud service and authentication gateway are planned, not installed. An offline historical demonstration is the approved scope.

## 2. The serving contract
Only the two fields below are accepted. Every calendar attribute is known before the predicted hour. The lookup is static for this retrospective period; no observed weather, target or rider components are loaded in serving. Restricting dates is essential because the year flag distinguishes only 2011 from 2012. A future model needs fresh data and a verified local holiday/season calendar.

| Pipeline field | Source at request time | Reason known |
|---|---|---|
| hr | Caller (integer 6–23) | Planned hour |
| weekday, mnth, yr | Calendar lookup keyed by date | Fixed date properties |
| holiday, workingday | Calendar lookup, US/DC calendar as encoded by UCI | Defined before 06:00 |
| season | Calendar lookup using dataset convention | Fixed by date |
| hour/month cycles, hour × working-day interaction | Fitted pipeline transformations | Computed exclusively from known fields |

Request: `{"date":"2012-09-24","hour":8}`. The response contains date, hour, non-negative continuous predicted rentals, experimental planning quantity (ceil of forecast + 93.99), empirical lower/upper limits and experimental peak alert (prediction ≥ 200). The fixed historical peak reference is 488. These latter outputs are separate research diagnostics, not automatic staffing instructions. Invalid dates, hours, extra fields and unauthorized API calls are refused; no silent substitution. Data leakage is also controlled by excluding casual and registered (sum equals target) and later observed weather.

## 3. Files and how to run them
Run in the existing course environment or install the tested dependencies below. Python 3.12 was used. The notebook should be run from `project/` or repository root. The model stays in `project/`, never copied into deploy.

| File | Purpose |
|---|---|
| ../project-evaluation.ipynb | Rebuilds the selected pipeline and card |
| model_card.json, lookup.parquet | Version, policy, training/test metrics, fixed calendar |
| serving.py | Validates, loads, predicts, writes batch CSV atomically |
| api.py, app.py, app.png | FastAPI and Streamlit share serving.predict; live screenshot |
| sample_requests.csv, expected_predictions.csv | Sixteen reference inputs and notebook outputs |
| *_proof.csv, test_evidence.json | Actual equivalence and failure results |
| test_serving.py, test_app.py | Executable regression tests |
| historical_fallback.csv | Independently readable historical rule export |
| cloud_cost.py, cloud_cost.csv | Reproducible tariff-based estimate |

From the repository root:

```bash
cd project
python -m pip install -r deploy/requirements.txt
python -m deploy.serving --input deploy/sample_requests.csv --output deploy/batch_output.csv
python -m deploy.serving --date 2012-09-24 --output deploy/daily_output.csv
python -m deploy.test_serving
python -m deploy.test_app
```

Generate a secret locally, then set the environment variable. PowerShell example:

```powershell
$env:BIKE_API_KEY = (python -c "import secrets; print(secrets.token_urlsafe(32))")
python -m uvicorn deploy.api:app --host 127.0.0.1 --port 8000
```

Linux/macOS equivalent: `export BIKE_API_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"`. Open http://127.0.0.1:8000/docs for the interactive API; set the X-API-Key header to your active key. GET /health checks model readiness. In a separate terminal, from project:

```bash
python -m streamlit run deploy/app.py
```

Open http://localhost:8501 if it does not open automatically. Choose a date between 2011-01-01 and 2012-12-31, then an hour. Download that day's CSV or expand the underlying table.

## 4. Proof that it works
All sixteen requests match the notebook for point forecast, planning quantity, range and alert, within absolute numeric tolerance 1e-8 for serialization; matching boolean flags and integer quantities are exact. The API test uses FastAPI's in-process HTTP client; Streamlit AppTest changes both widgets, reads each selected row from the actual displayed table, and checks the displayed rounded metric. The daily batch produces 18 rows. Server startup was also verified locally. The tests are reproducible without a real cloud account.

| Invalid request | Expected | Actual |
|---|---:|---:|
| Hour 25 / hour 5 | 422 | 422 |
| Invalid calendar date | 422 | 422 |
| Missing hour | 422 | 422 |
| Date outside period | 422 | 422 |
| String hour / injected target field | 422 | 422 |
| Missing or incorrect API key | 401 | 401 |
| Missing server secret | 503 | 503 |

The 16-row batch took 0.121 seconds in a warmed local process; median API request was 0.00985 seconds, maximum 0.0171 seconds. These are local results, excluding real network and container cold starts. Model artifact 8,935 bytes. The live Streamlit page was opened in Chromium and captured below. AppTest independently verifies the selected values and the actual daily table.

![Running Streamlit application](app.png)

## 5. Security and data protection
Treat deployment as a controlled service, not an exposed public endpoint. The API refuses requests when its secret is absent, uses constant-time comparison, and only accepts a typed date and hour. The model and lookup hashes are checked against the trusted card before loading. This detects accidental corruption but not a malicious change to all three artifacts; protect the repository, sign releases and restrict write access. Pickle/joblib is executable content, so never allow callers to upload models. The app is designed for local or authenticated internal use.

| Threat | Personal-level control | Organisational/platform control |
|---|---|---|
| Credential theft | Do not share keys; rotate after exposure | Secret manager, TLS, per-client identity and rotation |
| Invalid payload / model abuse | Use approved schema | Strict validation, body/traffic limits, reverse proxy |
| Model poisoning or tampering | Never load arbitrary joblib | Signed artifact, restricted Git merges, pinned dependencies |
| Service outage | Keep fallback CSV | Health check, alerting, last-good release, backups |
| Logging and exposure | Avoid personal details | Redacted logs, role-limited access, time-limited retention |
| Automated misallocation | Manager reviews alerts | Approval gate, cost/coverage targets, human override |

The UCI table contains aggregate counts rather than identifiable rider records. GDPR recital 26 excludes genuinely anonymous information; access logs (such as IP addresses) or future individual trip data may be personal data depending on identifiability and jurisdiction. For an EU controller, assess territorial applicability, lawful basis, minimisation, retention, rights and security; use a processor agreement and suitable transfer safeguards where applicable. Keep any future personal logs in an agreed EU region and assess US local obligations separately. Current sample requests need no identity. Avoid raw request bodies, secrets and individual traces in logs; retain only operational status, latency and model version for a proposed 30 days subject to policy. Pilot privately before any network exposure.

## 6. Cloud and cost
The example workload is 30 daily jobs (18 predictions each), 3,000 API requests and 30 dashboard session-hours per month, with 1 vCPU and 1 GiB per cloud container. The measured warm timings justify a conservative allowance of one second per API call; Cloud Run Jobs has a one-minute billing minimum, so allow 60 seconds per batch. For AWS, a shared 2 GiB instance can run both small services and cron; benchmark simultaneous users before launch. The app's live WebSocket sessions count as active time. Select EU regions (Belgium and Ireland), and use a local-time schedule with daylight-saving handling.

| Provider | Batch | API | App | Monthly USD (before free allowances) |
|---|---|---|---|---:|
| Google Cloud | Cloud Run Jobs + Scheduler | Cloud Run service | Cloud Run service | 3.08 |
| AWS | Lightsail VM + cron | Lightsail VM/FastAPI | Lightsail VM/Streamlit | 12.00 |

Google estimate: 1,800 × ($0.000018 CPU + $0.000002 memory) + $0.10 scheduler; 3,000 × ($0.000024 + $0.0000025) + $0.0012 API requests; 108,000 × ($0.000024 + $0.0000025) + ~$0.00072 app requests. AWS Lightsail's Linux public-IPv4 2 GB bundle is $12/month; all routes share it. These are approximate public-rate calculations, not a saved provider calculator quote; calculator links below permit checking regional rates. Free allowances, taxes, outbound bandwidth, storage, registry, secrets and logs excluded; monitor bills and cap scaling. No service is provisioned. Google Cloud scale-to-zero is preferred for intermittent use, while AWS provides predictable cost at the expense of patching and running an always-on server. App Runner is closed to new customers, so Lightsail is a practical alternative.

A 14.5% error reduction versus the proxy does not quantify monetary savings. At 2:1, Ridge's point cost is 117.48 versus 175.37 for the rule, but the experimental alert cost is 1,049; automatic action could erase benefits. The manager should estimate the value of avoided missed checks, staff time and false alarms, then compare it with cloud and maintenance costs. Do not equate weighted rental errors with dollars.

## 7. The architecture, updated
```mermaid
flowchart TD
    A["UCI historical CSV (real)"] --> B["Evaluation notebook (real)"]
    B --> C["Model + card + calendar (real)"]
    C --> D["serving.predict (real)"]
    D --> E["Batch CSV (real)"]
    D --> F["FastAPI (real)"]
    D --> G["Streamlit (real)"]
    E --> H["Supervisor review"]
    F --> H
    G --> H
    I["Scheduler / cloud / IAM (planned)"] -.-> E
    J["Fresh validation and monitoring (planned)"] -.-> B
```

## 8. Limits and what the stakeholder should know
The historic holdout was already observed in Part 2, and nested CV (93.80 MAE, SD 29.26) is the more cautious selection estimate. Test interval coverage is 81.3% versus the intended 90%. The experimental peak alert recalls 99.6% but produces 1,047 false alarms; the buffer increases the test's weighted cost to 151.90. Neither passes a manager approval gate. Use the point forecast only for offline review. Bad-weather category 3 has MAE 160.07, and non-working days relative MAE 43.47%. Station-level shortage, current demand and demographics are unmeasured.

If unavailable, use the exported historical fallback by hour and working-day type, explicitly label it and make no automated dispatch. Lesson 11 should monitor availability, invalid requests, actual-versus-predicted MAE, signed bias, empirical coverage, peak precision and recall, by-hour and bad-weather errors, and drift. Agree prospective approval targets with staff, evaluate on unseen current data, and retrain only with versioned time-aware evaluation. Reject current calendar requests until this validation is complete.

## 9. References
Amazon Web Services. (n.d.). *Amazon Lightsail pricing*. https://aws.amazon.com/lightsail/pricing/

Amazon Web Services. (n.d.). *AWS Pricing Calculator*. https://calculator.aws/

Amazon Web Services. (n.d.). *AWS App Runner availability change*. https://docs.aws.amazon.com/apprunner/latest/dg/apprunner-availability-change.html

European Parliament and Council of the European Union. (2016). *Regulation (EU) 2016/679*. Official Journal of the European Union. https://eur-lex.europa.eu/eli/reg/2016/679/oj/eng

Fanaee-T, H. (2013). *Bike sharing* [Data set]. UCI Machine Learning Repository. https://doi.org/10.24432/C5W894

FastAPI. (n.d.). *FastAPI documentation*. https://fastapi.tiangolo.com/

Google Cloud. (n.d.). *Cloud Run pricing*. https://cloud.google.com/run/pricing

Google Cloud. (n.d.). *Cloud Scheduler pricing*. https://cloud.google.com/scheduler/pricing

Google Cloud. (n.d.). *Google Cloud pricing calculator*. https://cloud.google.com/products/calculator

Scikit-learn developers. (n.d.). *Model persistence*. https://scikit-learn.org/stable/model_persistence.html

Streamlit. (n.d.). *App testing*. https://docs.streamlit.io/develop/concepts/app-testing
