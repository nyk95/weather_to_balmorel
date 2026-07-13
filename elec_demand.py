##----------------------------------------------------------##
## Electricity demand model 
##----------------------------------------------------------##

import numpy as np
import pandas as pd
from scipy.optimize import lsq_linear
import copy
import aux_funcs as func

class model:
    
    def __init__(self,config,t_start,t_end,region,exog_list=None,dow_dayseq='mt_f_s_s',n_clusters=None):
        self.m_type = config['model_type']
        self.t_start = t_start
        self.t_end = t_end
        self.t_offset=config['t_offset']
        self.region = region
        self.geo_points = func.points_in_geo(config,region)
        if n_clusters==None:
            self.n_clusters=func.n_clusters(config,region)
        else: 
            self.n_clusters=n_clusters 
        if exog_list == None:
            self.exog_list=['HOD','DOW','Temperature','Daylength','Holidays']      
        self.exog_list = exog_list
        self.dow_dayseq = dow_dayseq
        self.T_breakpoint = config['T_breakpoint']
        self.coef = None 
        self.resid = None
        # to keep all global informations that might be needed
        self.config = config
        
        
    #--------------------------------------------------------------#
    # update geo_points to have a cluster columns
    #--------------------------------------------------------------#       
    def update_geo_points_w_T_clusters(self):
        if self.n_clusters==1:
            self.geo_points['T_cluster'] = 0
        else:
            df_T = func.get_temperature(self.config['temperature_file'],self.geo_points,self.t_start,self.t_end)
            self.geo_points = func.get_cluster(self.geo_points, self.n_clusters, df_T, name='T_cluster')
        return None


    #--------------------------------------------------------------#
    # read measure demand used for fit and validating model : Y(t)
    #--------------------------------------------------------------#
    def demand_measured(self):
        file = self.config['measured_demand_folder']+'/demand_'+self.region+'.csv'
        df = pd.read_csv(file,index_col=0,parse_dates=True)
        df.index.name = 'Time' 
        df_slice = df.loc[self.t_start:self.t_end]
        return df_slice
    
    
    
    #--------------------------------------------------------------#
    # functions to make exogeneous data matrix for the model : X(t)
    #--------------------------------------------------------------#  
    
    # returns the full data matrix
    def get_data_table(self,include_meas=True,data_fit_col_names=[]):
        
        
        df_data = self.request_exog_inputs()
        # if measured data is also requested (for fitting)
        if include_meas == True:
            df_meas = self.demand_measured()
            df_data = df_data.join(df_meas,how='left')
            # Add Autoregressive terms if dynamic models
            if self.m_type[0] == 'Dynamic':
                for i in range(self.m_type[1]):
                    df_data['Demand_Lag'+str(i+1)] = df_data['Demand'].shift(i+1)
                    
        df_data = df_data.dropna()
        
        # because holiday package creates new holiday after certain year, eg. NL kings day
        # to make sure columns in data matrix while fitting the model match 
        # columns in simulation data matrix. .
        # if simumation data has more regressors than fit, get rid of those regressors
        # if simulation has less regressors than fit
        # make uncommon regressors from fit side to zero to have no effect 
        if len(data_fit_col_names)!=0:
            if include_meas==True:
                df_data_new = pd.DataFrame(index=df_data.index,columns=data_fit_col_names+['Demand'])
                df_data_new = df_data_new.fillna(0)
                common_columns = df_data.columns.intersection(data_fit_col_names+['Demand'])
            else:
                df_data_new = pd.DataFrame(index=df_data.index,columns=data_fit_col_names)
                df_data_new = df_data_new.fillna(0)
                common_columns = df_data.columns.intersection(data_fit_col_names)
            df_data_new[common_columns] = df_data[common_columns]
            df_data = df_data_new

        return df_data
    
    
    

    # Collect all exogenous features for demand model and output as a dataframe
    def request_exog_inputs(self):
        # Create dataframe to store exogenous variables
        df = pd.DataFrame()
        df['Time'] = pd.Series(pd.date_range(start=pd.Timestamp(str(self.t_start)+'-01-01 00:00')-pd.DateOffset(hours=self.t_offset), end=str(self.t_end)+'-12-31 23:00', freq='h'))
        df = df.set_index('Time')

        # Constant term in regression model
        if 'Intercept' in self.exog_list:
            df['Intercept'] = 1
        
        # add day of week
        if 'DOW' in self.exog_list:
            df_day = func.get_dow(df.index,self.dow_dayseq)
            df = df.join(df_day)
            
        # ad hour of day
        if 'HOD' in self.exog_list:
            df_hour = func.get_hod(df.index)
            df = df.join(df_hour)   
            
        # add Holidays
        if 'Holidays' in self.exog_list:
            country = func.get_country_name(self.config['country_region_mapping'],self.region)
            df_holidays = func.get_holiday(df.index,country)
            df.loc[df_holidays['Holiday']==1, 'DOW'] = 0
            # add july or august as a special holiday day type 
            # df['summer_break'] = 0
            # df.loc[(df.index.month==8)|(df.index.month==7), 'summer_break'] = 1

        # add Daylength
        if 'Daylength' in self.exog_list:
            df_daylength = func.get_daylength(self.geo_points,df.index)
            df = df.join(df_daylength)

        # add Terature
        if 'Temperature' in self.exog_list:
            df_T = func.get_temperature(self.config['temperature_file'],self.geo_points,self.t_start,self.t_end,self.t_offset)
            if 'T_cluster' not in self.geo_points.columns:
                self.update_geo_points_w_T_clusters()
            df_T_cluster = func.pop_weighted_mean(self.geo_points, df_T, name='T_cluster')
            df = df.join(df_T_cluster)
            # Backfill missing temperatures in hindcast if requested period exceeds dataset (due to setup['t_offset'])
            idx = df.columns[df.columns.str.startswith('T_cluster')]
            df[idx] = df[idx].fillna(method='bfill')
            
            # Non-linearities for least squares models
            # Piece wise function
            if len(self.config['T_breakpoint']) >=0:
                df_piecewise_temp = func.piecewise(df, 'T', self.config['T_breakpoint'])
                df = df.join(df_piecewise_temp)

        # One-hot encoding of categorical variables
        if 'HOD' in self.exog_list:
            df = pd.get_dummies(df, columns=['HOD'], prefix=['HOD'])
        if 'DOW' in self.exog_list:     
            df = pd.get_dummies(df, columns=['DOW'], prefix=['DOW'])
        # Interaction effects between HOD and other regressors
        iteraction_w_hod_vars = []
        drop_HOD = False
        if 'HOD_x_DOW' in self.exog_list:
            iteraction_w_hod_vars.append('DOW')
            drop_HOD=True
        if 'HOD_x_Daylength' in self.exog_list:
            iteraction_w_hod_vars.append('Daylength')
            drop_HOD=True
        if 'HOD_x_Temperature' in self.exog_list:
            iteraction_w_hod_vars.append('T_')
            iteraction_w_hod_vars.append('PW_')
            drop_HOD=True
        for i in range(0, len(iteraction_w_hod_vars)):
            df = df.join(func.dummy_interaction(df, 'HOD_', iteraction_w_hod_vars[i]))
        if drop_HOD==True:
            df = df.drop(columns=['HOD_'+str(i) for i in range(24)])      
        # Allocate space for autoregressive terms in dynamic models
        if self.m_type[0] == 'Dynamic':
            for n in range(self.m_type[1]):
                df['Demand_Lag'+str(n+1)] = np.zeros(len(df.index))

        return df


    # Fit least squares model and return coefficients and residuals
    def fit_lsq_w_ineq(self,df):

        A = np.array(df.drop('Demand', axis=1), dtype=np.float64) 
        b = np.array(df['Demand'], dtype=np.float64) 
        col_names = df.drop('Demand', axis=1).columns.tolist()
        temp_idx = np.where(np.char.startswith(col_names, 'T') == True)[0]   
        daylength_idx = np.where(np.char.startswith(col_names, 'Daylength') == True)[0]
        if len(self.T_breakpoint)>1:
            temp_cbp_idx = np.where(np.char.startswith(col_names, 'PW_'+str(self.T_breakpoint[1])+'_T') == True)[0]   
        # Constrain temperatures and daylength
        lb = np.full(len(col_names), -np.inf)
        ub = np.full(len(col_names), np.inf)
        # these coef cannot be +ve
        ub[temp_idx] = 0 
        ub[daylength_idx] = 0
        if len(self.T_breakpoint)>1:
            # these coef cannot be -ve
            lb[temp_cbp_idx] = 0

        # Fit model to data
        model_fit = lsq_linear(A, b, bounds=(lb, ub), max_iter=30000,  lsq_solver='exact', lsmr_tol='auto', verbose=2)

        # Model results
        coef = model_fit.x 
        resid = A @ coef - b
        
        return coef, resid



    # Simulate electricity demand  
    def simulate(self, df_exog, coef, init_cond):
     
        Y = np.zeros(len(df_exog))
        X = np.array(df_exog)

        # if dynamic model : simulate autoregressive effects
        if self.m_type[0] == 'Dynamic':
            n_lags = self.m_type[1]
            # Initial time step to get the lagged term of X
            for i in range(1,n_lags+1):
                X[0,-i] = init_cond  

            # simulate for all time steps recurrsively
            for t in range(0,len(Y)-1):
                Y[t] = X[t,:] @ coef
                # change X to get new values of lagged Y
                for i in range(1,n_lags+1):
                    if i <= n_lags-t:
                        X[t+1,-i] = init_cond
                    else:
                        X[t+1,-i] = Y[t-(n_lags-i)]

            # Final time step
            Y[-1] = X[-1,:] @ coef

        # if static model : one shot
        else:
            Y = X @ coef
            
        df = pd.DataFrame({'Demand': Y}, index=df_exog.index)
        # Cut away run-in period 
        df = df.loc[self.t_start:self.t_end]

        return df




    # Simulate the classic demand given a lower temperature threshold 
    def simulate_classic(self, df_exog, coef, init_cond, remove=['Heating']):

        # Simulate with actual temperature profile
        df_sim = self.simulate(df_exog, coef, init_cond)
        df_exog_adj = copy.deepcopy(df_exog)
        
        exog_names = df_exog.columns.tolist()
        # find indexes for temperature variables for all temperature clusters
        temp_idx = np.where(np.char.startswith(exog_names, 'T') == True)[0]
        if len(self.T_breakpoint) >= 1: # for heating breakpoint
            temp_idx_pw1 = np.where(np.char.startswith(exog_names, 'PW_'+str(self.T_breakpoint[0])+'_T') == True)[0]
        if (len(self.T_breakpoint) == 2) & ('cooling' in remove): # for cooling breakpoint 
            temp_idx_pw2 = np.where(np.char.startswith(exog_names, 'PW_'+str(self.T_breakpoint[1])+'_T') == True)[0]

        # Adjust all temperature columns to never go below/above than the temperature threshold
        # for removing cooling: 
        # first piece-wise element : T : min(T,CBP)
        # second piece-wise element : T - HBP : min(T_HBP, CBP-HBP)
        # third piece-wise element : T - CBP : min(T_CBP, CBP-CBP)
        # for removing heating : first piece-wise element needs adjustment as other elements are already min zero by defination
        # first piece-wise element : T : max(T,HBP)
        # second piece-wise element : T - HBP : max(T_HBP, HBP-HBP), HBP-HBP is zero so no need
        # third piece-wise element : T - CBP : max(T_CBP, HBP-CBP), HBP-CBP is -ve so no need        
        if 'heating' in remove:
            for i in temp_idx:
                df_exog_adj.iloc[:,i] = np.maximum(self.T_breakpoint[0], df_exog_adj.iloc[:,i])
        if 'colling' in remove:    
            if len(self.T_breakpoint)==2: # standard base, 2 BP : HBP,CBP
                df_exog_adj.iloc[:,i] = np.minimum(self.T_breakpoint[0], df_exog_adj.iloc[:,i])
                for i in temp_idx_pw1:
                    df_exog_adj.iloc[:,i] = np.minimum(self.T_breakpoint[1]-self.T_breakpoint[0], df_exog_adj.iloc[:,i])
                for i in temp_idx_pw2:
                    df_exog_adj.iloc[:,i] = np.minimum(self.T_breakpoint[1]-self.T_breakpoint[1], df_exog_adj.iloc[:,i])  
                            
            if len(self.T_breakpoint)==1: # edge case when there is only 1 BP and that is CBP
                for i in temp_idx:
                    df_exog_adj.iloc[:,i] = np.minimum(self.T_breakpoint[0], df_exog_adj.iloc[:,i])
                for i in temp_idx_pw1:
                    df_exog_adj.iloc[:,i] = np.minimum(self.T_breakpoint[0]-self.T_breakpoint[0], df_exog_adj.iloc[:,i])
                      
                
        # Simulate with temperature constraints imposed
        df_sim_const_temp = self.simulate(df_exog_adj, coef, init_cond)

        demand_tot = df_sim['Demand'].sum()
        demand_const_temp = df_sim_const_temp['Demand'].sum()
        print('\n Total demand : '+str(round(demand_tot))+'  Classic demand : '+str(round(demand_const_temp))+' estimated fraction : '+str(round(demand_const_temp/demand_tot,3))+' \n\n')
        return df_sim_const_temp











