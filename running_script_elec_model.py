from elec_demand import model
import aux_funcs as func
import yaml
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


config_fn = 'config.yml'
with open(config_fn) as file:
    config = yaml.load(file, Loader=yaml.FullLoader)

# initiate model
m = model(config,t_start='2015',t_end='2018',region='ES',n_clusters=1,exog_list=config['exog_list'])
m.update_geo_points_w_T_clusters()

# fit model
df_Xy = m.get_data_table()
coef, resid = m.fit_lsq_w_ineq(df_Xy)

df_X_fit = df_Xy.drop(columns='Demand')
init_cond = df_Xy['Demand'].mean()

# simulate
m.t_start='2016'
m.t_end='2019'
df_X_sim = m.get_data_table(include_meas=False,data_fit_col_names=df_X_fit.columns)
df_sim = m.simulate(df_X_sim, coef, init_cond)
# Simulate classic electricity demand
df_sim_classic = m.simulate_classic(df_X_sim, coef, init_cond, remove=['heating'])
df_meas = m.demand_measured()
fig, ax = plt.subplots()
df_meas.resample('d').mean().plot(ax=ax,label='meas',alpha=0.5,color='black')
df_sim.resample('d').mean().plot(ax=ax,label='sim_entire',alpha=0.5,color='blue')
df_sim_classic.resample('d').mean().plot(ax=ax,label='sim_classic',alpha=0.5,color='red')
ax.legend()
plt.show()


fig, ax = plt.subplots()
df_meas.plot(ax=ax,label='meas',alpha=0.5,color='black')
df_sim.plot(ax=ax,label='sim_entire',alpha=0.5,color='blue')
#df_sim_classic.plot(ax=ax,label='sim_classic',alpha=0.5,color='red')
ax.legend()
plt.show()



  