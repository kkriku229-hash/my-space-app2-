import numpy as np
import plotly.graph_objects as go
from skyfield.api import load
from datetime import datetime
import dash
from dash import dcc, html
from dash.dependencies import Input, Output, State

# --- 1. データ準備 ---
planets = load('de421.bsp')
ts = load.timescale()
AU_TO_KM = 149597870.7

planet_info = [
    ('水星', planets['mercury'], '#A5A5A5', 10, "ほぼなし"),
    ('金星', planets['venus'], '#E3BB76', 14, "二酸化炭素96.5%"),
    ('地球', planets['earth'], '#2E7D32', 16, "窒素78%, 酸素21%"),
    ('火星', planets['mars barycenter'], '#FF5252', 12, "二酸化炭素95%"),
    ('木星', planets['jupiter barycenter'], '#FFA726', 35, "水素90%"),
    ('土星', planets['saturn barycenter'], '#FFF176', 30, "水素96%"),
    ('天王星', planets['uranus barycenter'], '#4DD0E1', 22, "水素83%"),
    ('海王星', planets['neptune barycenter'], '#3F51B5', 22, "水素80%"),
]

# --- 2. アプリ設定 ---
app = dash.Dash(__name__)
server = app.server  # ← これがRenderでの公開に絶対必要だよ！

app.layout = html.Div(style={
    'backgroundColor': '#000000', 'color': 'white', 'height': '100vh', 'fontFamily': 'sans-serif', 'overflow': 'hidden'
}, children=[
    html.Div(style={'padding': '15px', 'textAlign': 'center'}, children=[
        html.H1("リアルタイム太陽系シミュレーター", style={'margin': '0', 'color': '#FFD700'}),
        html.Div(id='live-update-text', style={'fontSize': '20px', 'marginTop': '5px', 'color': '#00FF00'}),
    ]),
    dcc.Graph(id='live-update-graph', style={'height': '80vh'}, config={'scrollZoom': True}),
    dcc.Interval(id='interval-second', interval=1000, n_intervals=0),
    dcc.Store(id='next-update-store', data=60)
])

# --- 3. 更新処理 ---
@app.callback(
    [Output('live-update-graph', 'figure'), Output('live-update-text', 'children'), Output('next-update-store', 'data')],
    [Input('interval-second', 'n_intervals')],
    [State('next-update-store', 'data'), State('live-update-graph', 'figure')]
)
def update_everything(n, seconds_left, current_fig):
    now = datetime.now()
    seconds_left -= 1
    
    # 60秒経つか、最初の一回目の時に計算する
    if seconds_left <= 0 or current_fig is None:
        seconds_left = 60
        t = ts.now()
        sun = planets['sun']
        earth_obj = planets['earth']
        earth_pos = earth_obj.at(t).observe(sun).position.au

        fig = go.Figure()

        # 太陽の距離計算
        dist_sun_km = np.linalg.norm(earth_pos) * AU_TO_KM
        sun_hover = (f"<b>太陽</b><br>地球からの距離: {dist_sun_km:,.0f} km<br>"
                     f"新幹線(300km/h)で: 約{(dist_sun_km/300/24/365):,.1f} 年<extra></extra>")
        
        fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', marker=dict(size=40, color='orange', line=dict(width=3, color='yellow')),
                                 name='太陽', hovertemplate=sun_hover))

        theta = np.linspace(0, 2 * np.pi, 500)
        for name, body, color, size, atmosphere in planet_info:
            pos_au = body.at(t).observe(sun).position.au
            dist_orbit = np.sqrt(pos_au[0]**2 + pos_au[1]**2)
            dist_to_earth_km = np.linalg.norm(pos_au - earth_pos) * AU_TO_KM

            # 軌道（きどう：惑星が通る道）
            fig.add_trace(go.Scatter(x=dist_orbit * np.cos(theta), y=dist_orbit * np.sin(theta),
                                     mode='lines', line=dict(color=color, width=1.5), opacity=0.3, showlegend=False, hoverinfo='skip'))

            # 惑星本体
            hover = (f"<b>{name}</b><br>大気: {atmosphere}<br>地球から: {dist_to_earth_km:,.0f} km<br>"
                     f"新幹線(300km/h)で: 約{(dist_to_earth_km/300/24/365):,.1f} 年<extra></extra>")
            
            fig.add_trace(go.Scatter(x=[pos_au[0]], y=[pos_au[1]], mode='markers+text',
                                     marker=dict(size=size, color=color, line=dict(width=1, color='white')),
                                     name=name, text=[name], textposition="top center", hovertemplate=hover))

        fig.update_layout(paper_bgcolor='black', plot_bgcolor='black', dragmode='pan',
                          xaxis=dict(visible=False, scaleanchor="y", scaleratio=1),
                          yaxis=dict(visible=False), margin=dict(l=0, r=0, b=0, t=0))
        new_fig = fig
    else:
        # 60秒経っていないときは、今の図をそのまま使う
        new_fig = current_fig

    status = [html.Span(f"現在時刻: {now.strftime('%H:%M:%S')} "), html.Span(f" | 次の更新まで: {seconds_left}秒", style={'color': '#00FF00'})]
    return new_fig, status, seconds_left

if __name__ == '__main__':
    # ローカル（自分のPC）でテストする用の設定
    app.run(debug=False, port=8050)