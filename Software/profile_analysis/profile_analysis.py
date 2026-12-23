import os
import xml.etree.ElementTree as ET
from decimal import Decimal, ROUND_HALF_UP

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import wasserstein_distance

# Key steps for pressure profile
key_steps = ["Add", "Filter", "CMove", "FlushTubing", "PrimePumpForAdd", "Transfer"]


class _AnalysisStep:
    """Minimal step object used by the historical profile analysis."""

    def __init__(self, name, steps=None):
        self.name = name
        self.steps = steps or []


class _AnalysisXDL:
    """Minimal XDL object used by the historical profile analysis."""

    def __init__(self, steps):
        self.steps = steps


def rolling_apply(func, window, *arrays):
    """Apply ``func`` to a rolling window of one or more arrays."""
    values = [np.asarray(array) for array in arrays]
    size = len(values[0])
    result = np.full(size, np.nan, dtype=float)
    for index in range(window - 1, size):
        start = index - window + 1
        result[index] = func(*(value[start:index + 1] for value in values))
    return result


def _append_row(df, row):
    """Append one dataframe row. pandas 2 removed DataFrame.append."""
    return pd.concat([df, row.to_frame().T], ignore_index=True)


def calc_slope(x, y):
    """
    Calculates slope of x and y elements

    Args: 
        x(np.array): x data points
        y(np.array): y data points
    Returns:
        slope (np.float)
    """
    slope = np.polyfit(x, y, 1)[0]
    return slope

def get_xdl_obj(xdl_file):
    """
    Instantiates xdl and returns the respective xdl object.

    The published Nardil procedure uses historical step names such as
    SeparateReactionware. Those names are still required to match the
    archived logs, so the procedure is read from XML instead of being
    loaded through the current platform step library.
    """
    root = ET.parse(xdl_file).getroot()
    procedure = root.find("Procedure")
    if procedure is None:
        raise ValueError(f"No Procedure element found in {xdl_file}")

    steps = []
    for element in list(procedure):
        if not isinstance(element.tag, str):
            continue
        children = [
            _AnalysisStep(child.tag)
            for child in list(element)
            if isinstance(child.tag, str)
        ]
        steps.append(_AnalysisStep(element.tag, children))

    return _AnalysisXDL(steps)

def clean_log_file(log_file, xdl_obj):
    """
    Cleans log file by removing all the unnecesarry XDL steps.
    Most of them are going to be Base Steps, leaving only procedure
    steps and some "key" substeps.

    Args:
    log_file (str): log file containing all time stamps

    Returns:
    df_clean (dataframe): clean dataframe containing just the procedure steps
    and other "key" steps assigned as substeps

    """

    # Generate dataframe from log file
    df = pd.read_csv(
        log_file,
        sep='\t',
        header=None,
        names=["Start/End", "Time", "UUID", "Name", "Properties"])
    # Display full dataframe
    pd.set_option('display.max_rows', df.shape[0]+1)
    # Calculate actual time in seconds since start of reaction
    first_row = df.values[0][1]
    df['Normal time'] = df.apply(lambda row: row.Time - first_row, axis=1)
    # List of xdl steps
    xdl_steps = []  
    for step in xdl_obj.steps:
        xdl_steps.append(step.name)
        for substep in step.steps:
            if substep.name in key_steps:
                xdl_steps.append(substep.name)

    # Remove Async and Await steps
    xdl_steps = list(filter(lambda step: step != 'Async', xdl_steps))
    xdl_steps = list(filter(lambda step: step != 'Await', xdl_steps))

    # Delete rows where steps started and substeps
    df['xdl'] = df.Name.isin(xdl_steps)
    df_clean = df.drop(df[df.xdl == False].index)

    return df_clean

def extract_time_stamps(df_clean, xdl_obj):
    """
    Extracts the start and end time of every step and substep 
    of a given XDL file.

    Args:
        df_clean (dataframe): cleaned dataframe
        xdl_obj (): xdl object for steps analysis

    Returns:
        df_xdl (dataframe): dataframe containing all the time stamps
            in the order the xdl file was executed
        process_time (dict): Dictionary of steps and Tuple of window 
            they are located in 
    """
    # New dataframe
    column_names = ["Start/End", "Time", "UUID", "Name", "Properties"]
    df_xdl = pd.DataFrame(columns = column_names)
    
    process_time = {}

    # Iterate through xdl steps
    for step in xdl_obj.steps:
        # Ignore special steps
        if step.name == "Async" or step.name == "Await":
            continue
    
        # Reset indexing if rows were deleted
        df_clean = df_clean.reset_index(drop=True)
        
        # Find the begining of the step
        m_step = df_clean[(df_clean.Name == step.name) & (df_clean['Start/End'] == 'start')].index.values
        m_step = int(m_step[0])
        # Find the process ID
        process_id = df_clean.iloc[m_step]['UUID']
        # Find the end of the step based on process ID
        n_step = df_clean[(df_clean['UUID'] == process_id) & (df_clean['Start/End'] == 'end') ].index.values
        
        # If step has substeps
        if n_step.size > 0:
            
            n_step = int(n_step[0])
            time_start = df_clean['Normal time'].loc[m_step]
            time_end = df_clean['Normal time'].loc[n_step]
            
            
            # Creates dictionary with processes
            i = 2
            name = step.name
            while True:
                if name in process_time:
                    name = f'{step.name}_{i}'
                    i += 1
                else:
                    process_time[name] = (tuple((time_start, time_end)))
                    break

            # Add the start step to the new dataframe
            df_xdl = _append_row(df_xdl, df_clean.loc[m_step])
            
            # Iterate through substeps
            for substep in step.steps:
                # Reset indexing, in case anything was deleted beforehand
                df_clean = df_clean.reset_index(drop=True)
                # Ignore CMoves from PrimePump and FlushTubing
                if substep.name == 'PrimePumpForAdd' or substep.name == "FlushTubing":
                    continue
                # Key steps for substeps: Add, CMove, Flush, Prime
                elif substep.name in key_steps:
                    matches = df_clean[(df_clean.Name == substep.name) & (df_clean['Start/End'] == 'start')].index.values
                    if matches.size == 0:
                        continue
                    m = int(matches[0])
                    process_id = df_clean.iloc[m]['UUID']
                    n = df_clean[(df_clean['UUID'] == process_id) & (df_clean['Start/End'] == 'end') ].index.values
                    if n.size == 0:
                        continue
                    n = int(n[0])
                    
                    # Add this to the new dataframe
                    df_xdl = _append_row(df_xdl, df_clean.loc[m])
                    df_xdl = _append_row(df_xdl, df_clean.loc[n])
                            
            # Append end of step
            df_xdl = _append_row(df_xdl, df_clean.loc[n_step])
            # Delete anything else before the step
            df_clean = df_clean.drop(df_clean.head(n_step+1).index)
        else:
            # Can't find end step, so reaction failed at this point most likely
            break

    # Reset indexing before returning the dataframe
    df_xdl = df_xdl.reset_index(drop=True)

    return df_xdl, process_time

def calculate_pressure_change(pressure_file, window):
    """
    Calculates the chaange in pressure in three different ways: 
        pct change: % change of the last 2 data points
        std: standard deviation of the last 3 data points
        slope: grandient of the last three points

    Args:
        pressure_file (str): Name of file containing the pressure values
        window (tuple): Range in which each step is located 


    Returns:
        df_pressure (dataframe): dataframe containing the chnage 
        in pressure columns
        
        process_id (str): process ID for the window
    """
    # Generate dataframe from log file
    df_pressure = pd.read_csv(
        pressure_file,
        sep=',')

    window_1 = n = Decimal(window[0]).to_integral_value(rounding=ROUND_HALF_UP)
    window_2 = n = Decimal(window[1]).to_integral_value(rounding=ROUND_HALF_UP)

    # reset indexes
    df_pressure = df_pressure.reset_index(drop=True)
    # Find indexes of the window to be isolated
    n = df_pressure[(np.round(np.where(df_pressure['time'] % 1 == 0.5,
                                   df_pressure['time'] + 0.1,
                                   df_pressure['time'])) == window_1)].index.values
    m = df_pressure[(np.round(np.where(df_pressure['time'] % 1 == 0.5,
                                   df_pressure['time'] + 0.1,
                                   df_pressure['time'])) == window_2)].index.values
    n = int(n[0])
    m = int(m[0])

    # Remove all rows before n
    df_pressure = df_pressure.drop(df_pressure.index[:n])
    # Remove all rows after m
    df_pressure = df_pressure.drop(df_pressure.index[m-n+1:])

    # Normalize pressure values
    df_pressure['Normalized time'] =\
        (df_pressure['time'] - df_pressure['time'].min()) / \
            (df_pressure['time'].max() - df_pressure['time'].min())
    
    # Normalize pressure values
    df_pressure['Normalized pressure'] =\
        (df_pressure['pressure'] - df_pressure['pressure'].min()) / \
            (df_pressure['pressure'].max() - df_pressure['pressure'].min())
    
    # Calculate pct_change every two datapoints
    df_pressure['pct_change'] = (df_pressure['Normalized pressure'].pct_change(2))
    # Calculate std_dev revery 3 data points
    df_pressure['std'] = df_pressure['Normalized pressure'].rolling(3).std()

    # Widnow of 3 data points
    window = 3
    # Create new column in dataframe with slope
    df_pressure['slope'] = rolling_apply(calc_slope, window, df_pressure.time.values, df_pressure['Normalized pressure'].values)

    return df_pressure

def graph_file_generator(xdl_obj, log_files, pressure_files, change: str = 'slope'):
    """
    Produces a a graph of the normalized pressure of each step specified in the XDL object, and
    the respective graph of the slope, pct_change or std.

    It does this for all log_files in the directory

    Args:
        xdl_obj: XDL object for all xdl steps
        log_files: log files to be analyzed
        pressure_files: pressure files to be splitted into step sections
        change: Type of analysis to be plotted. It defaults to slope. Options are:
            slope,
            pct_change,
            std,

    """
    for log_file in log_files:
        # clean file from not main xdl steps
        cleaned_file = clean_log_file(log_file, xdl_obj)
        # retrieve time_stamps from the main xdl steps
        _, process_time = extract_time_stamps(cleaned_file, xdl_obj)

        # find pressure profile corresponding to the log_file
        for file in pressure_files:
            if log_file.removesuffix('_step_durations.tsv') \
                == file.removesuffix('_BME280Sensor.csv'):
                pressure_file = file
                
        # Create folder
        exp_name = pressure_file.removesuffix('_BME280Sensor.csv')
        # create video directory if it doesn't exist
        os.makedirs(exp_name, exist_ok=True)
        # Determine exp path
        excel_path = os.path.join(exp_name, f"{exp_name}.xlsx")

        with pd.ExcelWriter(excel_path) as writer:
            for step, _ in process_time.items():
                # Isolate step window
                df_pressure = calculate_pressure_change(pressure_file, process_time[step])
                # Save to an excel file with different sheets for each step
                df_pressure.to_excel(writer, index=False, sheet_name=step)
                # Plot normalized pressure of the respective step
                df_pressure.plot(x ='Normalized time', y='Normalized pressure', kind='line', title=step, c ='black', legend=None)
                # File name
                exp_path = os.path.join(exp_name, f"{exp_name}_{step}.png")
                # Save plot in the path
                plt.ylabel('Pressure')
                plt.xlabel('time')
                plt.savefig(exp_path, dpi=300)
                # Close plot
                plt.close()
                if change:
                    # Plot "change" in pressure
                    df_pressure.plot(x ='Normalized time', y=change, kind='line', title=f'{step}_{change}', c ='black')
                    # Change name
                    exp_path = os.path.join(exp_name, f"{exp_name}_{step}_{change}.png")
                    # Save plot
                    plt.ylabel('Pressure')
                    plt.xlabel('time')
                    plt.savefig(exp_path, dpi=300)
                    plt.legend(False)
                    # Close plot
                    plt.close()
            
def calculate_w_distance(exp_names, xdl_obj, standard_file, plot=False):
    """
    Calculates the wasserstein_distance between two plots
    Args:
        exp_names (list): list of all experiment names
        step (str): XDL step to be analized e.g. Evaporation, WashSolid
        analsyis (str): Type of analysis to be taken. Options are:
            pressure,
            slope,
            pct_change, 
            slope
    Returns:
        df_distance: dataframe containing 
    """
    w_dict = {}

    # Get cleaned steps from one log file
    cleaned_file = clean_log_file(f'{exp_names[0]}_step_durations.tsv', xdl_obj)
    _, xdl_steps = extract_time_stamps(cleaned_file, xdl_obj)
    
    for step, _ in xdl_steps.items():
        # to store w distance values
        w_values = []
        for exp_name in exp_names:
            excel_file = os.path.join(exp_name, f'{exp_name}.xlsx')
            excel_file_2 = standard_file

            # If the step was completed create dataframe, otherwise assign 1000 as a W. Distance
            with pd.ExcelFile(excel_file) as workbook:
                sheet_names = workbook.sheet_names
            if f'{step}' not in sheet_names:
                w_values.append(1000)
            else:
                # Dataframe for step
                df = pd.read_excel(excel_file, sheet_name=f'{step}', usecols = 'F')
                # Standard dataframe
                df_2 = pd.read_excel(excel_file_2, sheet_name=f'{step}', usecols = 'B')

                d1 = df['Normalized pressure'].values
                d2 = df_2['Normalized pressure'].values
                # Calculate wasserstein_distance, earth mover
                w_distance = wasserstein_distance(df['Normalized pressure'], df_2['Normalized pressure'])*1000
                # Append values
                w_values.append(w_distance)

        w_dict[f"Step_{step}"] = w_values

    if plot:
        # Plot heatmaps for the W. distances for all the experiments
        xticklabels = [step.removeprefix('Step_') for step, _ in xdl_steps.items()]

        i = 0
        means = []
        stds = []
        for exp_name in exp_names:
            wd_values = []
            for key , value in w_dict.items():
                wd_values.append(value[i])

            i += 1
            plt.figure()
            ax = plt.axes()
            df = pd.DataFrame (wd_values, columns = ['WD'])
            df_2 = df.transpose()
            means.append(float(df['WD'].mean()))
            stds.append(float(df['WD'].std()))

            sns.heatmap(
                df_2,
                annot=False,
                fmt="g",
                cmap='binary',
                square= True,
                cbar_kws={"orientation": "horizontal"},
                cbar=False,
                vmin=0,
                vmax=500,
                yticklabels=False,
                xticklabels=xticklabels)
                
            # ax.set_title(f'{exp_name}')
            plt.savefig(exp_name, dpi=300, bbox_inches = 'tight')
            # print(exp_name)
            # print(float(df.mean()))
        # print(means)
        # print(stds)

    return w_dict

def generate_standard(xdl_obj, standards):
    """
    Produces a standandard.xls file based on the files given
    
    Args:
        standards (list): List of experiment names that are going to use
            as standards
        process_time (list): list of steps to be considered

    """
    standard_file = 'Standard.xlsx'
    # Get cleaned steps from one log file
    cleaned_file = clean_log_file(f'{standards[0]}_step_durations.tsv', xdl_obj)
    _, xdl_steps = extract_time_stamps(cleaned_file, xdl_obj)

    with pd.ExcelWriter(standard_file) as writer:
        # Iterate through the steps
        for step, _ in xdl_steps.items():
                standards_df = []
                # Iterate through all standards
                for filename in standards:
                        # Create a dataframe 
                        df_std = pd.read_excel(
                                f'{filename}/{filename}.xlsx',
                                sheet_name=f'{step}',
                                usecols = ('Normalized time', 'Normalized pressure'))

                        # Add dataframe to list
                        standards_df.append(df_std)
                
                # Use more points for inteprolation in evaporate steps
                if step.startswith("Evaporate"):
                        x_points = 10000
                else:
                        x_points = 300

                interpolations_x = []
                interpolations_y = []

                for standard in standards_df:
                        # Split x in x_points points
                        mean_x_axis = np.linspace(0,1,x_points)
                        # Interpolate and average pressure
                        ys_interp = [np.interp(mean_x_axis, standard['Normalized time'], 
                                standard['Normalized pressure']) for i in range(len(standard['Normalized time']))]
                        mean_y_axis = np.mean(ys_interp, axis=0)
                        interpolations_x.append(mean_x_axis)
                        interpolations_y.append(mean_y_axis)


                x_np_average = np.mean(interpolations_x, axis=0)
                y_np_average = np.mean(interpolations_y, axis=0)

                df_avg = pd.DataFrame(columns=['Normalized time', 'Normalized pressure'])
                df_avg['Normalized time'] = x_np_average.tolist()
                df_avg['Normalized pressure'] = y_np_average.tolist()

                df_avg.to_excel(writer, index=False, sheet_name=step)