##----------------------------------------------------------##
## COP model 
##----------------------------------------------------------##

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import aux_funcs as func
import yaml


config_fn = 'config.yml'
with open(config_fn) as file:
    config = yaml.load(file, Loader=yaml.FullLoader)


class model:
    
    def __init__(self,config,t_start,t_end,region,source='air',sink='water',average_cop=3.5):
        self.t_start = t_start
        self.t_end = t_end
        self.region = region
        self.geo_points = func.points_in_geo(config,region)
        self.source=source
        self.sink=sink
        self.cop_eqn_par = config['cop_eqn_par']
        self.sink_temp_par = config['sink_temp_par']
        self.source_temp_par = config['source_temp_par']
        self.average_cop = average_cop
        # to keep all global informations that might be needed
        self.config = config
    
     
    def get_T(self):
        df_T = func.get_temperature(self.config['temperature_file'],self.geo_points,self.t_start,self.t_end)
        self.geo_points['T_cluster'] = 0
        return df_T
    
    def simulate(self):
        df_T = self.get_T()
        df_T = func.pop_weighted_mean(self.geo_points, df_T, name='T_cluster')
        sink_temp = self.sink_temp_par[self.sink][0] + self.sink_temp_par[self.sink][1]*df_T
        source_temp = self.source_temp_par[self.source][0] + self.source_temp_par[self.source][1]*df_T
        delta_temp = sink_temp - source_temp
        # To avoid unrealistically small temp diff, a min temp diff of 15 K is introduced
        delta_temp = delta_temp.clip(lower=15)
        cop_ts = self.cop_eqn_par[self.source+'_source'][0] + self.cop_eqn_par[self.source+'_source'][1]*delta_temp + self.cop_eqn_par[self.source+'_source'][2]*delta_temp**2

        return cop_ts
    
            
   