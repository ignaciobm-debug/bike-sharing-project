"""Streamlit historical demand dashboard using serving.predict."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from deploy.serving import predict, resources, fallback, HOURS, RequestError
import datetime as dt
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title='Bike Sharing | Demand planning',page_icon='🚲',layout='wide')
st.markdown("""
<style>
.block-container {max-width:1100px;padding-top:4rem;padding-bottom:2rem}
[data-testid="stMetric"] {border:1px solid #d5e0dc;border-radius:12px;padding:15px}
</style>
""",unsafe_allow_html=True)
st.caption('CAPITAL BIKESHARE  /  OPERATIONS ANALYTICS  /  CHAPTER 3')
st.title('Hourly demand planner')
st.write('Review expected system-wide rentals and prioritise monitoring before the morning planning meeting.')
st.warning('Historical demonstration only: 2011–2012. Not a current forecast or a station-level availability estimate.')
try:
    _,card,_=resources()
    left,right=st.columns([2,1])
    with left:
        date=st.date_input('Planning date (Washington, DC)',dt.date(2012,9,24),min_value=dt.date(2011,1,1),max_value=dt.date(2012,12,31))
    with right:
        hour=st.selectbox('Hour of day',list(HOURS),index=2,format_func=lambda h:f'{h:02d}:00')
    request=predict(date.isoformat(),hour)
    forecast=pd.DataFrame([predict(date.isoformat(),h) for h in HOURS])
    st.info('Experimental buffer and peak alerts failed the approval gate; use the point forecast for retrospective review only.')
    st.subheader('Selected hour')
    a,b,c,d=st.columns(4)
    a.metric('Expected rentals',f"{request['prediction']:.0f}")
    b.metric('Experimental buffer',f"{request['planning_quantity']:,}")
    c.metric('Empirical range',f"{request['lower']:.0f}–{request['upper']:.0f}")
    d.metric('Experimental alert','Review' if request['peak_alert'] else 'Routine')
    chart=go.Figure()
    chart.add_scatter(x=forecast.hour,y=forecast.upper,mode='lines',line={'width':0},showlegend=False)
    chart.add_scatter(x=forecast.hour,y=forecast.lower,mode='lines',fill='tonexty',fillcolor='rgba(16, 130, 110, .15)',line={'width':0},name='Empirical 90% range')
    chart.add_scatter(x=forecast.hour,y=forecast.prediction,mode='lines+markers',name='Point forecast',line={'color':'#087f71','width':3})
    chart.add_scatter(x=forecast.hour,y=forecast.planning_quantity,mode='lines',line={'color':'#d18b24','dash':'dash'},name='Experimental buffer')
    chart.add_scatter(x=forecast.loc[forecast.peak_alert,'hour'],y=forecast.loc[forecast.peak_alert,'prediction'],mode='markers',marker={'color':'#be3d3d','size':10},name='Experimental alert')
    chart.update_layout(title='Expected daily demand',xaxis_title='Hour (local time)',yaxis_title='Rentals/hour',legend={'orientation':'h','y':-0.2},height=370,margin={'l':40,'r':20,'t':50,'b':70})
    chart.update_xaxes(dtick=2)
    st.plotly_chart(chart,width='stretch')
    st.caption(f"Model: {card['family']} · {card['model_version']} · Point estimate and conservative planning quantity are separate. The range is empirical, not a guarantee.")
    st.download_button('Download daily forecast CSV',forecast.to_csv(index=False),'daily_forecast.csv','text/csv')
    with st.expander('All 18 hours and fallback guidance'):
        st.dataframe(forecast,width='stretch',hide_index=True)
        st.write(f'Historical hour/day-type estimate: {fallback(date.isoformat(),hour):.1f} rentals/hour. Use a previously exported profile if the system is unavailable.')
    with st.expander('When not to trust this forecast'):
        st.write('Weather, events, station availability and current growth are not captured. Validate against fresh data before real use. Recorded rentals may understate unmet demand; the manager makes final decisions.')
except RequestError as exc:
    st.error(str(exc))
except Exception:
    st.error('Forecast unavailable. Refer to the previously approved historical profile.')
