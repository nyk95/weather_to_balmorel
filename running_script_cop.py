import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import yaml
from cop import model

def plot_sim(cop,filename):
    fig, ax = plt.subplots(2,1,figsize=(10,7))
    cop.loc[ref_year_to_plot].plot(ax=ax[0],color='blue')
    cop.resample('m').mean().plot(ax=ax[1],color='blue')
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
source_list = ['air']
sink_list = ['air','water']
print('COP model simulation : start year = '+t_start+', end year = '+t_end)
df_final = pd.DataFrame()
Path(config['model_output_folder']+'cop/').mkdir(parents=True, exist_ok=True)
for source in source_list:
    for sink in sink_list:
        for reg in reg_list:
            print('Currently simulating : '+reg)
            m = model(config,t_start=t_start,t_end=t_end,region=reg,source=source,sink=sink)
            cop = m.simulate()
            df_final = pd.concat([df_final,cop.rename(columns={'T_cluster_0':reg})],axis=1)

            filename=config['model_output_folder']+'cop/'+reg+'_'+source+'_'+sink+'.png'
            plot_sim(cop,filename)
            
        
        df_final.to_csv(config['model_output_folder']+'cop/cop_'+source+'_'+sink+'.csv')
        df_final.resample('y').mean().to_csv(config['model_output_folder']+'cop/cop_'+source+'_'+sink+'_yearly_avg.csv')










































