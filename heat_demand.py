##----------------------------------------------------------##
## Heat demand model 
##----------------------------------------------------------##

import numpy as np
import pandas as pd
import aux_funcs as func
import yaml
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt


class model:
    
    def __init__(self,config,t_start,t_end,region,annual_demand=None):
        self.t_start = t_start
        self.t_end = t_end
        self.region = region
        self.geo_points = func.points_in_geo(config,region)
        self.T_set = config['T_set']
        self.T_desired = config['T_desired']
        self.diurnal_structure = config['diurnal_structure']
        self.annual_demand = annual_demand
        # to keep all global informations that might be needed
        self.config = config
        
        
    
     
    def get_T(self):
        df_T = func.get_temperature(self.config['temperature_file'],self.geo_points,self.t_start,self.t_end)
        self.geo_points['T_cluster'] = 0
        return df_T
    
    
    def simulate(self):
        
        df_T = self.get_T()
        if self.diurnal_structure == 'deg_day':
            df = self.simulate_deg_days_profile(df_T)
        elif self.diurnal_structure == 'w2h':
            df = self.simulate_deg_days_profile(df_T)
            # to do : read the diurnal structure from w2h and multiply
            print('Currently not available, returning deg day profiles')
        elif self.diurnal_structure == 'deg_hour':
            df = self.simulate_deg_hours_profile(df_T)
        else: 
            df=None
            print('Define proper diurnal structure/model type')
        return df
        
           
    
    def simulate_deg_days_profile(self,df_T): 

        df_T_daily = df_T.resample('D').mean()
        thrshld = df_T_daily<self.T_set
        df = pd.DataFrame(0,index=df_T_daily.index,columns=df_T_daily.columns)
        df[thrshld] = self.T_desired - df_T_daily[thrshld]       
        df = df.resample('H').ffill()
        # Get the last day in the resampled dataframe
        last_day = df.index[-1]
        missing_hours = pd.date_range(start=last_day, periods=24, freq='H')
        df = df.reindex(missing_hours.union(df.index), method='ffill')
        if self.annual_demand != None:
            df = df*(self.annual_demand*df.index.year.unique().shape[0])/(df.sum())
        df = func.pop_weighted_mean(self.geo_points, df, name='T_cluster')
        #df = df.rename()
        return df

            
            
    def simulate_deg_hours_profile(self,df_T):
        

        df_T_daily = df_T.resample('D').mean()
        thrshld = df_T_daily<self.T_set
        #thresholding on daily level otherwise everyday some hours heating is required
        df_thrshld = pd.DataFrame(0,index=df_T_daily.index,columns=df_T_daily.columns)
        df_thrshld[thrshld] = 1      
        df_thrshld = df_thrshld.resample('H').ffill()
        # Get the last day in the resampled dataframe
        last_day = df_thrshld.index[-1]
        missing_hours = pd.date_range(start=last_day, periods=24, freq='H')
        df_thrshld = df_thrshld.reindex(missing_hours.union(df_thrshld.index), method='ffill')
        df = self.T_desired - df_T
        df = df*df_thrshld
        df = df.clip(lower=0)
        if self.annual_demand != None:        
            df = df*(self.annual_demand*df.index.year.unique().shape[0])/(df.sum())
        df = func.pop_weighted_mean(self.geo_points, df, name='T_cluster')        
            
            
        return df    
            
            
            
            
            
            