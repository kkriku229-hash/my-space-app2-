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

# 惑星情報と大気の詳細データ
planet_info = [
    ('水星', planets['mercury'], '#A5A5A5', 10, "ほぼなし（微量の酸素、ナトリウム）"),
    ('金星', planets['venus'], '#E3BB76', 14, "二酸化炭素96.5%, 窒素3.5%"),
    ('地球', planets['earth'], '#2E7D32', 16, "窒素78%, 酸素21%, アルゴン0.9%"),
    ('火星', planets['mars barycenter'], '#FF5252', 12, "二酸化炭素95%, 窒素2.7%, アルゴン1.6%"),
    ('木星', planets['jupiter barycenter'], '#FFA726', 35, "水素90%, ヘリウム10%"),
    ('土星', planets['saturn barycenter'], '#FFF176', 30, "水素96%, ヘリウム3%, メタン0.4%"),
    ('天王星', planets['uranus barycenter'], '#4DD0E1', 22, "水素83%, ヘリウム15%, メタン2%"),
    ('海王星', planets['neptune barycenter'], '#3F51B5', 22, "水素80%, ヘリウム19%, メタン1%"),
]

# 背景の星の座標を固定
np.random.seed(42)
N_STARS = 150
STARS_X = np.random.uniform(-45, 45, N_STARS)
STARS_Y = np.random.uniform(-45, 45, N_STARS)

# --- 2. アプリ設定 ---
app = dash.Dash(__name__)
server = app.server

app.layout = html.Div(style={
    'backgroundColor': '#000000', 'color': 'white', 'height': '100vh', 'fontFamily': 'sans-serif', 'overflow': 'hidden'
}, children=[
    html.Div(style={'padding': '15px', 'textAlign': 'center', 'position': 'absolute', 'width': '100%', 'zIndex': '10'}, children=[
        html.H1("リアルタイム太陽系シミュレーター", style={'margin': '0', 'color': '#FFD700', 'textShadow': '0 0 10px rgba(255,215,0,0.5)'}),
        html.Div(id='live-update-text', style={'fontSize': '20px', 'marginTop': '5px', 'color': '#00FF00'}),
    ]),
    dcc.Graph(id='live-update-graph', style={'height': '100vh', 'width': '100vw'}, config={'scrollZoom': True}),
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
    
    if seconds_left <= 0 or current_fig is None:
        seconds_left = 60
        t = ts.now()
        sun_obj = planets['sun']
        earth_obj = planets['earth']
        earth_pos = earth_obj.at(t).observe(sun_obj).position.au
        
        # 月のデータを取得（地球に対する相対位置）
        moon_obj = planets['moon']
        moon_rel_pos = moon_obj.at(t).observe(earth_obj).position.au

        fig = go.Figure()

        # 背景の星
        fig.add_trace(go.Scatter(x=STARS_X, y=STARS_Y, mode='markers',
                                 marker=dict(size=1.5, color='white', opacity=0.3),
                                 hoverinfo='skip', showlegend=False))

        # 太陽
        dist_sun_km = np.linalg.norm(earth_pos) * AU_TO_KM
        sun_hover = (f"<b>太陽</b><br>地球からの距離: {dist_sun_km:,.0f} km<br>"
                     f"新幹線(300km/h)で: 約{(dist_sun_km/300/24/365):,.1f} 年<extra></extra>")
        
        fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', 
                                 marker=dict(size=60, color='rgba(255, 165, 0, 0.2)'),
                                 hoverinfo='skip', showlegend=False))
        
        fig.add_trace(go.Scatter(x=[0], y=[0], mode='markers', 
                                 marker=dict(size=30, color='orange', line=dict(width=2, color='yellow')),
                                 name='太陽', hovertemplate=sun_hover))

        theta = np.linspace(0, 2 * np.pi, 500)
        # 軌道描画用の共通設定（土星の環削除により、全ての惑星で同じロジックに）
        for name, body, color, size, atmosphere in planet_info:
            pos_au = body.at(t).observe(sun_obj).position.au
            x, y = pos_au[0], pos_au[1]
            dist_orbit = np.linalg.norm(pos_au[:2]) 
            dist_to_earth_km = np.linalg.norm(pos_au - earth_pos) * AU_TO_KM

            # 軌道
            fig.add_trace(go.Scatter(x=dist_orbit * np.cos(theta), y=dist_orbit * np.sin(theta),
                                     mode='lines', line=dict(color=color, width=1), 
                                     opacity=0.2, showlegend=False, hoverinfo='skip'))

            # 土星の円（環）の描画処理を削除しました

            # 惑星本体
            hover = (f"<b>{name}</b><br>大気構成: {atmosphere}<br>地球から: {dist_to_earth_km:,.0f} km<br>"
                     f"新幹線(300km/h)で: 約{(dist_to_earth_km/300/24/365):,.1f} 年<extra></extra>")
            
            fig.add_trace(go.Scatter(x=[x], y=[y], mode='markers+text',
                                     marker=dict(size=size, color=color, line=dict(width=1, color='white')),
                                     name=name, text=[name], textposition="top center", hovertemplate=hover))
            
            # 地球の描画処理の直後に月を追加
            if name == '地球':
                moon_x = x + moon_rel_pos[0]
                moon_y = y + moon_rel_pos[1]
                
                # 月の軌道（地球に対する相対軌道）
                # 描写用に少し大きく見せる調整が必要かもしれないが、まずは他の惑星と同じ条件で
                dist_moon_orbit = np.linalg.norm(moon_rel_pos[:2])
                fig.add_trace(go.Scatter(x=x + dist_moon_orbit * np.cos(theta), 
                                         y=y + dist_moon_orbit * np.sin(theta),
                                         mode='lines', line=dict(color='#C0C0C0', width=1), # グレー
                                         opacity=0.2, showlegend=False, hoverinfo='skip'))
                
                # 月本体
                # 他の惑星と同じ表示条件（テキストあり、ホバーあり）
                # サイズは地球より小さく、色はグレー
                dist_moon_to_earth_km = np.linalg.norm(moon_rel_pos) * AU_TO_KM
                # 新幹線年数計算は地球基準で
                moon_hover = (f"<b>月</b><br>大気構成: ほぼなし<br>地球から: {dist_moon_to_earth_km:,.0f} km<br>"
                             f"新幹線(300km/h)で: 約{(dist_moon_to_earth_km/300/24/365):,.3f} 年<extra></extra>")
                
                fig.add_trace(go.Scatter(x=[moon_x], y=[moon_y], mode='markers+text',
                                         marker=dict(size=5, color='#C0C0C0', line=dict(width=1, color='white')), # サイズ小さめ
                                         name='月', text=['月'], textposition="top center", hovertemplate=moon_hover))

        fig.update_layout(
            paper_bgcolor='black', plot_bgcolor='black', dragmode='pan',
            uirevision='constant', 
            xaxis=dict(visible=False, scaleanchor="y", scaleratio=1, range=[-35, 35]),
            yaxis=dict(visible=False, range=[-35, 35]), 
            margin=dict(l=0, r=0, b=0, t=0),
            showlegend=False
        )
        new_fig = fig
    else:
        new_fig = current_fig

    status = [html.Span(f"現在時刻: {now.strftime('%H:%M:%S')} "), html.Span(f" | 次の更新まで: {seconds_left}秒", style={'color': '#00FF00'})]
    return new_fig, status, seconds_left

if __name__ == '__main__':
    app.run(debug=False, port=8050)
