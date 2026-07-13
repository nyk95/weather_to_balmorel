##----------------------------------------------------------##
## This script contains common auxiliary functions 
##----------------------------------------------------------##

import numpy as np
import pandas as pd
from scipy.stats import t
from suntimes import SunTimes
import holidays
from pathlib import Path
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
import geopandas as gpd
from scipy.spatial import cKDTree



# Get a time series of Temperature
def get_temperature(file,geo_points,t_start,t_end,t_offset=0):
    df = pd.read_csv(file,index_col=0,parse_dates=True)
    df.index.name = 'Time'

    col = geo_points.index.astype(str)
    start = pd.Timestamp(t_start+'-01-01 00:00') - pd.DateOffset(t_offset)
    end = pd.Timestamp(t_end+'-12-31 23:00')
    df_slice = df[col].loc[start:end]
    
    return df_slice




def get_cluster(geo_points, n, df_T, name='T_cluster'):

    features = np.array(df_T).T
    scaler = StandardScaler()
    scaled_features = scaler.fit_transform(features)
    # Initialize kmeans object
    kmeans = KMeans(
        init="random",
        n_clusters=n,
        n_init=10,
        max_iter=300,
        random_state=42
    )
    # Determine clusters
    kmeans.fit(scaled_features)
    #Labels indicating which data points belong together in clusters
    labels = kmeans.labels_[:]
    df = pd.DataFrame(labels, columns=[name], index=geo_points.index)
    geo_points = geo_points.join(df)
    
    return geo_points


    

# Create a time series of national holidays
def get_holiday(time_range, country, custom_holiday_file=None):
    # Instantiate holiday object for country
    if time_range.year.min() != time_range.year.max():
        year_range = range(time_range.year.min(),time_range.year.max())
    else:
        year_range = range(time_range.year.min(),time_range.year.min())

    holidays_obj = holidays.country_holidays(country, years=year_range)
    holidays_obj.observed = False
    holiday_list = []

    for date, holiday_name in sorted(holidays_obj.items()): 
        holiday_list.append(holiday_name)
    
    # Create dataframe to store holidays
    df_holidays = pd.DataFrame(0,index=time_range,columns=['Holiday'])
    df_holidays['Holiday'] = np.full(len(time_range), np.nan)

    # make 1 if there is holiday on that date
    for i in holiday_list:
        dates = holidays_obj.get_named(i)
        for j in dates:
            df_holidays.loc[(df_holidays.index.year == j.year) & (df_holidays.index.month == j.month) & (df_holidays.index.day == j.day)] = 1
    
    # add universal and region specific custom holiday
    if custom_holiday_file!=None:       
        df_custom_holidays = pd.read_excel(custom_holiday_file, sheet_name='Include')
        df_custom_holidays_region = df_custom_holidays.loc[(df_custom_holidays['Country'] == 'All') | (df_custom_holidays['Country'] == country)]

        # Put custom holidays into holidays dataframe
        for i in range(0, len(df_custom_holidays_region)):
            df_holidays.loc[(df_holidays.index.month == df_custom_holidays_region['Month'].iloc[i]) & (df_holidays.index.day == df_custom_holidays_region['DAY_TYPE'].iloc[i]), 'Holiday'] = 1

    return df_holidays

# gets Dataframe with interactions between dummy variable a and dummy variable b
def dummy_interaction(df, dummy_a, dummy_b):
    a = df.columns[df.columns.str.startswith(dummy_a)]
    b = df.columns[df.columns.str.startswith(dummy_b)]

    names = [(col1 + '_x_' + col2) for col1 in a for col2 in b]
    interactions = [(df[col1].mul(df[col2]).values) for col1 in a for col2 in b]

    df = pd.DataFrame(np.transpose(interactions), columns=names, index=df.index)

    return df


# create a time series of day of week
def get_dow(time_range,dayseq='mf_s_s'):
    df_day =  pd.DataFrame(0,index=time_range,columns=['DOW'])
    if dayseq=='mf_s_s':
        df_day.loc[time_range.weekday<= 4, 'DOW'] = 1
        df_day.loc[time_range.weekday== 5, 'DOW'] = 2
        df_day.loc[time_range.weekday== 6, 'DOW'] = 3
    elif dayseq=='mt_f_s_s':
        df_day.loc[time_range.weekday<= 3, 'DOW'] = 1
        df_day.loc[time_range.weekday== 4, 'DOW'] = 2
        df_day.loc[time_range.weekday== 5, 'DOW'] = 3  
        df_day.loc[time_range.weekday== 6, 'DOW'] = 4
    elif dayseq=='mf_ss':  
        df_day.loc[time_range.weekday<= 4, 'DOW'] = 1
        df_day.loc[time_range.weekday>= 5, 'DOW'] = 2                        
    
    return df_day

# create a time series of hour of day
def get_hod(time_range):
    df_hour = pd.DataFrame(0,index=time_range,columns=['HOD'])
    df_hour['HOD'] = df_hour.index.hour
    return df_hour

# Create a time series of daylengths, not used as done hourly : very slow
def get_daylength_old(geo_points, time_range):
    
    df_daylength = pd.DataFrame(0,index=time_range,columns=['Daylength'])

    longitude, latitude = geo_points['Longitude'].mean(), geo_points['Latitude'].mean()
    sun_obj = SunTimes(longitude, latitude, altitude=0)

    for t in range(0,len(time_range)):
        try:
            delta_sec = sun_obj.durationdelta(time_range[t])
            delta_hours = round(delta_sec.total_seconds()/3600, 2)
            df_daylength.loc[t,'Daylength'] = delta_hours
        except Exception: # Special case if daylength cannot be calculated due to polar position
            if delta_sec == 'Not calculable : PD':
                df_daylength.loc[t,'Daylength'] = 24
            elif delta_sec == 'Not calculable : PN':
                df_daylength.loc[t,'Daylength'] = 0
            else:
                print('Some issue with daylength object for : '+t+' , check exog data matrix')

    return df_daylength



# this is faster as is done daily
def get_daylength(geo_points, time_range):


    idx = pd.DatetimeIndex(time_range)

    lon = geo_points['Longitude'].mean()
    lat = geo_points['Latitude'].mean()

    sun = SunTimes(lon, lat, altitude=0)

    # Reduce hourly → daily
    days = idx.normalize()
    unique_days = days.unique()

    # Compute once per day 
    def _daylength(day):
        try:
            delta = sun.durationdelta(day)
            return round(delta.total_seconds() / 3600, 2)
        except Exception as e:
            msg = str(e)
            if 'PD' in msg:
                return 24
            elif 'PN' in msg:
                return 0
            else:
                raise

    daylength_daily = pd.Series(
        data=[_daylength(d) for d in unique_days],
        index=unique_days,
        name="Daylength"
    )

    # broadcast back to hours
    df_daylength = daylength_daily.reindex(days).set_axis(idx).to_frame()

    return df_daylength


    
    
# Make piecewise function from dataframe based on variable name and threshold value
def piecewise(df, var, thr):
    var_col = df.columns[df.columns.str.startswith(var)]
    df_final = pd.DataFrame(index=df.index)
    for j in range(len(thr)):
        names = [('PW_' + str(thr[j]) + '_' + i) for i in var_col]
        pw = [np.multiply((df[i] - thr[j]).values, ((df[i] - thr[j]) > 0).astype('int').values) for i in var_col]
        df_temp = pd.DataFrame(np.transpose(pw), columns=names, index=df.index)
        df_final = df_final.join(df_temp)
        
    return df_final   



# Fit data to t distribution and return parameters
def fit_t(x):
    t_params = t.fit(x)
    return t_params

# Sample random variables from a t distribution
def sample_t(t_params, s):
    r = t.rvs(df=t_params[0], loc=t_params[1], scale=t_params[2], size=s)
    return r

# Make piecewise function : older function for only 1 breakpoint
def piecewise_old(df, var, thr):
    var_col = df.columns[df.columns.str.startswith(var)]
    names = [('PW_' + str(thr) + '_' + i) for i in var_col]
    pw = [np.multiply((df[i] - thr).values, ((df[i] - thr) > 0).astype('int').values) for i in var_col]
    df = pd.DataFrame(np.transpose(pw), columns=names, index=df.index)
    
    return df



def check_if_dir_exists(destination_path):
    Path(destination_path).mkdir(parents=True, exist_ok=True)
    
def get_country_name(file,region):
    df = pd.read_csv(file)
    return df.loc[df['Region']==region[:2],'Country'].item()




# Perform population weighted mean of columns given the cluster labels are given in model object
def pop_weighted_mean(geo_points, df_T, name='T_cluster'):
    df = pd.DataFrame(index=df_T.index)
    for cluster, geo_points_grouped in geo_points.groupby(name):        
        col_idx = geo_points_grouped.index.astype(str).tolist()
        weights = geo_points_grouped["Pop_weight"].values
        df.loc[:,name+'_'+str(cluster)] = (df_T[col_idx]*weights/weights.sum()).sum(axis=1)

    return df








# Returns a dataframe with the geographical positions from the grid file located within an region in the polygon file
def points_in_geo(config,region):
    # Import region geometry
    gdf_polygons = gpd.read_file(config['geo_polygon_file'])
    gdf_region = gdf_polygons.loc[gdf_polygons['id'] == region]

    # Import sampling grid points and make a geo dataframe
    df_points = pd.read_excel(config['grid_file'])
    gdf_points = gpd.GeoDataFrame(df_points, crs='epsg:4326', geometry=gpd.points_from_xy(df_points.Longitude, df_points.Latitude))

    # Find points within geometry
    gdf_intersect_points = gpd.sjoin(gdf_points, gdf_region, how='inner')

    # Construct regular dataframe with desired information
    df = pd.DataFrame(gdf_intersect_points[['Name', 'Latitude', 'Longitude']])
    df = df.set_index('Name')

    # Import population data 
    pop = gpd.read_file(config['population_file'])
    pop = pop.to_crs('epsg:4326')

    # Select population point samples inside region
    pop_region = gpd.sjoin(pop, gdf_region, how='inner')

    # Associate all population samples to their nearest sampling points
    gdf_pop_points = ckd_nearest(pop_region.to_crs('epsg:7416'), gdf_intersect_points.to_crs('epsg:7416')) # Why are we changing to 7416 (maybe 7416 captures distances better) ?? CHECK THIS

    # Sum all population samples for each sampling point
    gdf_pop_points_sum = gdf_pop_points.drop(columns='geometry').groupby('Name').sum()

    # Put population weight into dataframe
    df['Pop_weight'] = gdf_pop_points_sum['TOT_P_2018'] / gdf_pop_points_sum['TOT_P_2018'].sum() # have the pop gdf col name to be TOT_P, remove 2018
    
    
    return df




# Find the nearest neighbour to gdB in gdA (gdA and gdB representing geo dataframes)
def ckd_nearest(gdA, gdB):
    nA = np.array(list(gdA.geometry.centroid.apply(lambda x: (x.x, x.y))))
    nB = np.array(list(gdB.geometry.centroid.apply(lambda x: (x.x, x.y))))
    btree = cKDTree(nB)
    dist, idx = btree.query(nA, k=1)
    gdB_nearest = gdB.iloc[idx].drop(columns="geometry").reset_index(drop=True)
    gdf = pd.concat(
        [
            gdA.reset_index(drop=True),
            gdB_nearest,
            pd.Series(dist, name='dist')
        ], 
        axis=1)

    return gdf



# Determine the number of clusters for a given region based on its latitudinal span
def n_clusters(config,region):
    gdf_polygons = gpd.read_file(config['geo_polygon_file'])
    gdf_region = gdf_polygons.loc[gdf_polygons['id'] == region]
    latitude_range = float((gdf_region.bounds['maxy'] - gdf_region.bounds['miny']).iloc[0])

    n = int(max(1, round(latitude_range*config['clusters_per_degree_lat'])))

    return n







