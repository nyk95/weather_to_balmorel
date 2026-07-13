import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import yaml
from heat_demand import model

def plot_sim(heat_demand,filename):
    fig, ax = plt.subplots(2,1,figsize=(10,7))
    heat_demand.loc[ref_year_to_plot].plot(ax=ax[0],color='blue')
    heat_demand.resample('m').mean().plot(ax=ax[1],color='blue')
    ax[0].legend(['Hourly Profile of the year '+ref_year_to_plot])
    ax[1].legend(['Mothly average profile'])
    fig.suptitle(reg)
    plt.savefig(filename)
    
    
config_fn = 'config.yml'
with open(config_fn) as file:
    config = yaml.load(file, Loader=yaml.FullLoader)    

ref_year_to_plot = '2012'
reg_list = config['region_list']
t_start = config['t_start_sim']
t_end = config['t_end_sim']
print('Heat demand model simulation : model type = '+config['diurnal_structure']+', start year = '+t_start+', end year = '+t_end)
df_final = pd.DataFrame()
Path(config['model_output_folder']+'heat_demand/').mkdir(parents=True, exist_ok=True)

for reg in reg_list:
    print('Currently simulating : '+reg)
    m = model(config,t_start=t_start,t_end=t_end,region=reg)
    heat_demand = m.simulate()
    df_final = pd.concat([df_final,heat_demand.rename(columns={'T_cluster_0':reg})],axis=1)

    filename=config['model_output_folder']+'heat_demand/'+reg+'.png'
    plot_sim(heat_demand,filename)
    
df_final.to_csv(config['model_output_folder']+'heat_demand/heat_demand.csv')
df_final.resample('y').mean().to_csv(config['model_output_folder']+'heat_demand/heat_demand_yearly_avg.csv')


