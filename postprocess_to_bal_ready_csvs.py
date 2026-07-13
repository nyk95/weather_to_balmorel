import pandas as pd
from pathlib import Path

def check_if_dir_exists(destination_path):
    Path(destination_path).mkdir(parents=True, exist_ok=True) 

elec_demand_file = 'Data/simulation_results/elec_demand/elec_demand.csv'
heat_demand_file = 'Data/simulation_results/heat_demand/heat_demand.csv'
heat_demand_corr_fac_file = 'Data/simulation_results/heat_demand/heat_demand_yearly_avg.csv' 
cop_air_air_file = 'Data/simulation_results/cop/cop_air_air.csv'
cop_air_air_corr_fac_file = 'Data/simulation_results/cop/cop_air_air_yearly_avg.csv'   
cop_air_water_file = 'Data/simulation_results/cop/cop_air_water.csv'
cop_air_water_corr_fac_file = 'Data/simulation_results/cop/cop_air_water_yearly_avg.csv'   
orig_hotwater_profile_file = 'Data/input_data/DH_VAR_T.txt'
orig_cop_g2w_profile_file = 'Data/input_data/COP_VAR_T_G2W_bal.xlsx'
        
output_folder_for_step2 = 'Data/Bal_ready_csvs/'
check_if_dir_exists(output_folder_for_step2)
resh_areas = pd.read_csv('Data/input_data/RESH_areas.csv')['Areas'].to_list()

# Heat demand
df_heat = pd.read_csv(heat_demand_file,index_col=0,parse_dates=True)
df_heat_fac = pd.read_csv(heat_demand_corr_fac_file,index_col=0,parse_dates=True)
df_cop_air_air = pd.read_csv(cop_air_air_file,index_col=0,parse_dates=True)
df_cop_air_air_fac = pd.read_csv(cop_air_air_corr_fac_file,index_col=0,parse_dates=True)
df_cop_air_water = pd.read_csv(cop_air_air_file,index_col=0,parse_dates=True)
df_cop_air_water_fac = pd.read_csv(cop_air_water_corr_fac_file,index_col=0,parse_dates=True)
df_dh_var = pd.read_csv(orig_hotwater_profile_file,sep='\t')

df_heat_profile_indiv_user = df_heat.copy()
df_heat_corr_factor_indiv_user = df_heat_fac.copy()
cols_rename = {}
for reg in df_heat.columns:
    cols_rename[reg] = reg+'_IDVU-SPACEHEAT'

df_heat_profile_indiv_user = df_heat_profile_indiv_user.rename(columns=cols_rename)
df_heat_profile_indiv_user.to_csv(output_folder_for_step2+'heat_profile_indiv_user_residential.csv')    
df_heat_profile_indiv_user.to_csv(output_folder_for_step2+'heat_profile_indiv_user_tertiary.csv')    
df_heat_corr_factor_indiv_user = df_heat_corr_factor_indiv_user.rename(columns=cols_rename)
df_heat_corr_factor_indiv_user.index = df_heat_corr_factor_indiv_user.index.year
df_heat_corr_factor_indiv_user.to_csv(output_folder_for_step2+'heat_yearly_corr_factors_indiv_user_residential.csv')
df_heat_corr_factor_indiv_user.to_csv(output_folder_for_step2+'heat_yearly_corr_factors_indiv_user_tertiary.csv')

df_heat_profile_resh = pd.DataFrame(index=df_heat.index)
df_heat_corr_factor_resh = pd.DataFrame(index=df_heat_fac.index)
df_hotwater_profile_resh = pd.DataFrame(index=range(8736))
for resh_reg in resh_areas:
    reg = resh_reg.split('_')[0]
    if resh_reg.split('_')[0] == 'FI':
        reg = 'FIN'
    df_heat_profile_resh = df_heat_profile_resh.join(df_heat[reg].rename(resh_reg),how='left')
    df_heat_corr_factor_resh = df_heat_corr_factor_resh.join(df_heat_fac[reg].rename(resh_reg),how='left')
    
    df_dh_var_reg = df_dh_var.loc[df_dh_var['Area'] == reg+'_IDVU-HOTWTR']
    df_dh_var_reg = df_dh_var_reg.loc[df_dh_var_reg['User']=='TERTIARY']
    df_dh_var_reg = df_dh_var_reg.reset_index()
    df_hotwater_profile_resh = df_hotwater_profile_resh.join(df_dh_var['Value'].rename(resh_reg),how='left')
    
df_heat_profile_resh.to_csv(output_folder_for_step2+'heat_profile_resh.csv')    
df_heat_corr_factor_resh.index = df_heat_corr_factor_resh.index.year
df_heat_corr_factor_resh.to_csv(output_folder_for_step2+'heat_yearly_corr_factors_resh.csv')    
df_hotwater_profile_resh.to_csv(output_folder_for_step2+'hotwater_profile_resh.csv')    

 
 
# COP    
df_cop_air_air_profile = pd.DataFrame(index=df_cop_air_air.index)
df_cop_air_air_corr_factor = pd.DataFrame(index=df_cop_air_air_fac.index)
df_cop_air_water_profile = pd.DataFrame(index=df_cop_air_water.index)
df_cop_air_water_corr_factor = pd.DataFrame(index=df_cop_air_water_fac.index)
df_cop_ground_water_profile = pd.DataFrame(index=range(8736))
for resh_reg in resh_areas:
    reg = resh_reg.split('_')[0]
    if resh_reg.split('_')[0] == 'FI':
        reg = 'FIN'
        
    df_cop_air_air_profile = df_cop_air_air_profile.join(df_cop_air_air[reg].rename(resh_reg),how='left')
    df_cop_air_air_corr_factor = df_cop_air_air_corr_factor.join(df_cop_air_air_fac[reg].rename(resh_reg),how='left')
    df_cop_air_water_profile = df_cop_air_water_profile.join(df_cop_air_water[reg].rename(resh_reg),how='left')
    df_cop_air_water_corr_factor = df_cop_air_water_corr_factor.join(df_cop_air_water_fac[reg].rename(resh_reg),how='left')
    
      
df_cop_air_air_profile.to_csv(output_folder_for_step2+'cop_air_air_profile.csv')
df_cop_air_air_corr_factor.index = df_cop_air_air_corr_factor.index.year
df_cop_air_air_corr_factor.to_csv(output_folder_for_step2+'cop_air_air_corr_factors.csv')
df_cop_air_water_profile.to_csv(output_folder_for_step2+'cop_air_water_profile.csv')
df_cop_air_water_corr_factor.index = df_cop_air_water_corr_factor.index.year    
df_cop_air_water_corr_factor.to_csv(output_folder_for_step2+'cop_air_water_corr_factors.csv') 
df_cop_ground_water_profile = pd.read_excel(orig_cop_g2w_profile_file)    
df_cop_ground_water_profile = df_cop_ground_water_profile.pivot_table(
        index=["S", "T"],   
        columns="A ",            
        values="V",
        aggfunc="sum"              
    )
    
df_cop_ground_water_profile = df_cop_ground_water_profile.reset_index().drop(columns=['S','T'])
df_cop_ground_water_profile.to_csv(output_folder_for_step2+'cop_ground_water_profile.csv') 
 
 
  
# # Electricity demand 
# df_elec = pd.read_csv(elec_demand_file,index_col=0,parse_dates=True)   
# df_elec_profile = pd.DataFrame(index=df_elec.index)
# for reg in df_heat.columns:
#     reg_to_copy = reg[:2]
#     df_elec_profile = df_elec_profile.join(df_elec[reg_to_copy].rename(reg),how='left')

# df_elec_profile.to_csv(output_folder_for_step2+'classic_demand.csv')    

