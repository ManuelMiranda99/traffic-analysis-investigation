"""Exporta el panel y el contexto a data/export/ (CSV) para compartir (Actividad 04).

Agrega al panel las banderas de eventos atípicos (D-18) y el calendario. data/ no se versiona.
Uso: uv run --group analysis python scripts/export_dataset.py
"""
import os, shutil
import pandas as pd
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
p = pd.read_parquet('data/processed/panel.parquet')
p = p[p.qc_missing_reason.isna() | (p.qc_missing_reason != 'antes_del_inicio')].copy()
e = pd.read_csv('context/eventos_atipicos.csv', dtype=str)
PROG = {'cierre_obra', 'evento_masivo'}
p['fecha'] = p.date.dt.strftime('%Y-%m-%d')
p['hhmm'] = p.slot_local.dt.strftime('%H:%M')
p['evento_atipico'] = False; p['evento_programado'] = False; p['evento_tipo'] = ''
for _, r in e.iterrows():
    m = (p.fecha == r.fecha) & (p.corridor_id == r.corridor_id)
    if isinstance(r.sentido, str) and r.sentido in ('entrada', 'salida'):
        m &= p.direction == r.sentido
    if isinstance(r.hora_ini, str):
        m &= p.hhmm >= r.hora_ini
    if isinstance(r.hora_fin, str):
        m &= p.hhmm < r.hora_fin
    p.loc[m, 'evento_atipico'] = True
    if r.tipo in PROG: p.loc[m, 'evento_programado'] = True
    p.loc[m, 'evento_tipo'] = p.loc[m, 'evento_tipo'].where(p.loc[m, 'evento_tipo'] == '', p.loc[m, 'evento_tipo'] + ';') + r.tipo
cal = pd.read_csv('context/calendario.csv')[['fecha', 'dia_pago', 'black_friday', 'feriado', 'vacaciones_escolares']]
p = p.merge(cal, on='fecha', how='left').drop(columns=['hhmm', 'fecha'])
p['slot_local'] = p.slot_local.dt.strftime('%Y-%m-%d %H:%M')
p['date'] = p.date.dt.strftime('%Y-%m-%d')
p['requested_at_utc'] = p.requested_at_utc.dt.strftime('%Y-%m-%dT%H:%M:%SZ')
out = 'data/export/'; os.makedirs(out, exist_ok=True)
p.to_csv(out + f'panel_guatemala_{p.date.min()}_a_{p.date.max()}.csv', index=False)
for f in ['eventos_atipicos.csv', 'dias_revisados.csv', 'calendario.csv']:
    shutil.copy('context/' + f, out + f)
pd.read_parquet('context/lluvia_horaria.parquet').to_csv(out + 'lluvia_horaria.csv', index=False)
g = p[p.provider == 'google']
print(len(p), 'filas;', 'google con evento:', g.evento_atipico.sum(), 'programado:', g.evento_programado.sum())
print(g[g.evento_atipico].groupby(['date', 'route_id', 'evento_tipo']).size())
