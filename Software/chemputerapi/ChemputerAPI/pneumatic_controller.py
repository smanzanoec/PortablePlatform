from typing import Optional
import sys
import os
import re
import logging
import socket
import threading
from .device import ChemputerDevice
from .pump_valve_api import _SimChemputerEthernetDevice
import time
import csv
import math
from scipy.stats import linregress
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib import style

BUF = 115200
# TODO This should be provided in the graph
TCP_PORT = 5000


class PneumaticController(ChemputerDevice):
    """
    Class to control sensorhub in Baristabot
    """
    def __init__(self, device_name: str, address: str) -> None:
        # Flag to stop sensor threading
        self._stop_sensor: bool = False    
        # Time intervals for readings
        self.time_interval = 1
        # Initialize start time of pressure monitoring.
        self.start_time = time.time()
        # Initialize threads dictionary
        self.threads = {}
        # Lock threading
        self.lock = threading.RLock()
        # Exp_name used
        self._exp_names = []
        
        # Intstantiate plot
        self.fig = plt.figure()
        # Style to use
        style.use('ggplot')
        # Add subplots
        self.ax1 = self.fig.add_subplot(2,1,1)
        self.ax2 = self.fig.add_subplot(2,1,2)
        
        # Sockect connection
        self.name = device_name
        self.client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.client.settimeout(0.1)
        self.connect_to_board(address)
        
        # Name for I2C channels
        self.i2c_channel = {
            1: ("1"),
            2: ("2"),
            3: ("4"),
            4: ("8"),
            5: ("16"),
            6: ("32"),
            7: ("64"),
            8: ("128"),
        }
        #CH12 is used as the outlet of the schlenk line. CH10 is the p.pump
        self.channel_commands = {
            1: ("CH1", "CH6","CH11"),
            2: ("CH2", "CH7","CH11"),
            3: ("CH3", "CH8","CH11"),
            4: ("CH4", "CH9","CH11"),
            5: ("CH5", "CH12","CH11"),
        }
        self.evaporation_threasholds = {
            "ethanol": (-0.3, -0.1, -0.3, -0.1),
            "diethylether": (0.5, 1.5, -1.5, -0.5),
        }

        # Main logger
        self.logger = logging.getLogger("chempiler")

    def connect_to_board(self, address: str):
        try:
            # Here should be a tuple of IP address and port
            self.client.connect((address, TCP_PORT))
        except Exception:
            raise ConnectionError(
                f'Unable to connect to Arduino: {address}:{TCP_PORT}')
        # return client

    def build_cmd(self, pin_name: str, mode: str, value: int = None) -> str:
        #Create the comands. MUX calls to switch the channels, BME280, RP to read the pressure
        if mode == 'RP':
            return f'MUX,W,{pin_name};BME280,RP;'
        elif mode == 'RH':
            return f'MUX,W,{pin_name};BME280,RH;'
        elif mode == 'W' and value is not None:
            return f'{pin_name},W,{value};'
        return None

    def read_pin(self, pin_name: str, parameter: str) -> bytes:
        self.send(self.build_cmd(pin_name, parameter))
        answer = self.receive()
        # Waiting time to avoid overlapping of multiple sensors
        time.sleep(0.1)
        return answer

    def write_pin(self, pin_name: str, value: int) -> bytes:
        self.send(self.build_cmd(pin_name, 'W', value))

    def send(self, cmd: str) -> None:
        self.client.sendall(cmd.encode())
        time.sleep(0.1)

    def receive(self) -> bytes:
        try:
            chunk = self.client.recv(BUF)
            return chunk.decode()
        except socket.timeout:
            return None
            # raise Exception("Socket timeout")
        except UnicodeDecodeError:
            pass
            # raise ConnectionError(
            #     f"Can't decode device reply {chunk} !" from None

    def switch_vacuum(self, channel:int) -> None:
        """
        Brings everything to the vacuum line. Switches on 
        vacuum valce, inert gas valve and pump

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8. 
        """
        self.logger.info(f'Switching channel {channel} to vacuum.')
        
        # Turn off inert gas valve, vacuum valve and pump
        self.write_pin(self.channel_commands[channel][0], 255)
        self.write_pin(self.channel_commands[channel][1], 255)
        self.write_pin(self.channel_commands[channel][2], 255)

    def switch_nitrogen(self, channel: int) -> None:
        """
        Brings everything back to inert gas line. Switches off 
        vacuum and inert gas valves

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8. 
        """
        self.logger.info(f'Switching channel {channel} to nitrogen.')
        
        # Turn off inert gas valve, vacuum valve and pump
        self.write_pin(self.channel_commands[channel][0], 0)
        self.write_pin(self.channel_commands[channel][1], 0)
        self.write_pin(self.channel_commands[channel][2], 0)

    def switch_empty(self, channel: int, on=True) -> None:
        """
        Switches inert gas valve to empty line

        Args:
            channel (int): Channel to turn on/off valve. Integer 1-8. 
            on (bool): True or False for pump to be on. Defaults to on
        """
        if on:
            self.logger.info(f'Switching ON valve to inert gas line in channel {channel}')
            self.write_pin(self.channel_commands[channel][0], 255)
            time.sleep(1)
        else:
            self.logger.info(f'Switching OFF valve to inert gas line in channel {channel}')
            self.write_pin(self.channel_commands[channel][0], 0)
            time.sleep(1)

    def switch_pump(self, on:bool = True) -> None:
        """
        Switches the pump on or off

        Args:
            on (bool): True or False for pump to be on. Defaults to on
        """
        # If on, turn on the pump (CH11 in BB)
        if on:
            self.logger.info(f'Switching pump ON.')
            self.write_pin("CH11", 255)
        # else turn the off the pump (CH11 in BB)
        else:
            self.logger.info(f'Switching pump OFF.')
            self.write_pin("CH11", 0)

    def switch_stirrer(self, on:bool = True, value:Optional[int]=60) -> None:
        """
        Switches the fan stirrer on for reagants

        Args:
            on (bool): True or False for pump to be on. Defaults to on
        """
        # If on, turn on the fan (CH12 in BB)
        if on:
            self.logger.info(f'Switching stirring ON.')
            # Kick start the fan
            self.write_pin("CH12", 255)
            time.sleep(0.2)
            # Change to actual stirring speed
            self.write_pin("CH12", value)
        # else turn the off the fan (CH12 in BB)
        else:
            self.logger.info(f'Switching stirring OFF.')
            self.write_pin("CH12", 0)
            
    def read_pressure(self, channel: int) -> float:
        """
        Reads the pressure from the specified channel

        Args:
            channel (int): Channel to monitor pressure on. Integer from 1-8.
        """
        # Read pin for pressure
        response = self.read_pin(self.i2c_channel[channel], parameter='RP')
        # If response is a str continue, else return "-"
        if isinstance(response, str):
            # Obtain numeric value from str
            pressure = re.findall('\d*\.?\d+', response)
            # If list is 1, pressure was not read
            if len(pressure) == 1:
                return "-"
            # Return just the pressure value, ignoring BME280
            else:
                return float(pressure[1])
        else:
            return "-"

    def read_humidity(self, channel: int) -> float:
        """
        Reads the humidity from the specified channel

        Args:
            channel (int): Channel to monitor pressure on. Integer from 1-8.
        """
        # Read pin for pressure
        response = self.read_pin(self.i2c_channel[channel], parameter='RH')
        # If response is a str continue, else return "-"
        if isinstance(response, str):
            # Obtain numeric value from str
            humidity = re.findall('\d*\.?\d+', response)
            # If list is 1, pressure was not read
            if len(humidity) == 1:
                return "-"
            # Return just the pressure value, ignoring BME280
            else:
                return float(humidity[1])
        else:
            return "-"

    def monitor_pressure(self, channel:int, sensor_dir:str) -> None:
        """
        Monitor pressure in the specified channel as a background process

        Args:
            channel (int): Channel to monitor pressure on. Integer from 1-8.
        """
        
        self.logger.info(f'Monitoring pressure in channel {channel}')

        # Time_stamp
        time_stamp = round(time.time()-self.start_time)
        
        exp_name = sensor_dir.split('/')[-1]
        file_path = os.path.join(sensor_dir,f'{exp_name}_channel_{channel}-{time_stamp}.txt')
        

        self._exp_names.append(exp_name)

        # Set flag to False
        self._stop_sensor = False
        
        # Start daemon pressure monitoring process
        target = self._monitor_pressure_target
        args = (channel, file_path)
        self.sensor_thread = threading.Thread(
            target=target, daemon=True, args=(args[0], args[1]))
        
        self.threads[self.sensor_thread] = (args[0],args[1])

        self.sensor_thread.start()
        
        # Avoiding reading multiple sensors at the same time
        time.sleep(0.2)

    def stop_sensors(self) -> None:
        """Terminates background sensor reading thread.

        """
        self._stop_sensor = True
        for sensor in self.threads:
            sensor.join()

    def restart_sensors(self) -> None:
        """Restarts sensors terminated previously
        """
        # For each thread saved, restart monitoring using previous arguments
        for thread in self.threads.copy():
            _channel = self.threads[thread][0]
            _exp_name = self.threads[thread][1]
            self.monitor_pressure(channel=_channel, sensor_dir=_exp_name)
            
            # Update/remove thread from dictionary
            del self.threads[thread]

    def interval_reading(self, interval) -> None:
        """modifies time for reading pressures
        """
        self.time_interval = interval

    def _monitor_pressure_target(self, channel, file_path):
        """
        Function used as target of daemon process for monitoring pressure.
        Takes pressure readings every two seconds, and after the first 100
        readings calculates slopes on every reading.

        Args:
            channel (int): Channel of cartridge to monitor pressure. Integer from 1-8.
            exp_name (str): Name of the experiment to store pressures
        """
        self.time_stamp = round(time.time()-self.start_time)
        
        # Create a file with the experiment name and the channel
        with open(f'{file_path}', "w") as log:
            wr = csv.writer(log)
            wr.writerow(("time", "pressure", "slope_3", "slope_100", "slope_s3", "humidity"))

        i=0
        while True:
            with self.lock:
                # Save variable to check if further changes occur via interval_time
                last_interval = self.time_interval
                if self.time_interval >= 1:
                    # Sleep for time_interval
                    for _ in range(self.time_interval):
                        # If the variable hasn't change, continue sleeping
                        if last_interval == self.time_interval:
                            # Sleep for 1 second before hecking again
                            time.sleep(1)
                        # If variable changed, break the loop and start reading pressure
                        # with new time_interval
                        else:
                            break
                else:
                    time.sleep(self.time_interval)
                # Read the pressure from specified channel
                pressure = self.read_pressure(channel)
                # Read the humidity from specified channel
                humidity = self.read_humidity(channel)
                # Record time of pressure reading
                seconds = round((time.time()-self.start_time), 2)
                # Safety net if pressure value returned as "-"
                if isinstance(pressure, float):
                    # Read values to calculate slopes
                    df = pd.read_csv(f'{file_path}')
                    times = df.time.values.tolist()
                    pressures = df.pressure.values.tolist()
                    slope_100 = None
                    slope_3 = None
                    slope_s3 = None
                    # Calculate slopes_3 after enough data was obtained
                    if i > 5:
                        t_s3 = times[-3:]
                        p_s3 = pressures[-3:]
                        slope_3 = round(linregress(t_s3, p_s3)[0], 3)
                    # Calculate slopes_s3 after enough data was obtained
                    if i > 10:
                        slopes = df.slope_3.values.tolist()
                        t_s3 = times[-3:]
                        s3 = slopes[-3:]
                        slope_s3 = round(linregress(t_s3, s3)[0], 3)
                    # Calculate slopes_s100 after enough data was obtained
                    if i > 100:
                        t_s100 = times[-100:]
                        p_s100 = pressures[-100:]
                        slope_100 = round(linregress(t_s100, p_s100)[0], 3)
                    # Record time, pressure, and all slopes calculated into the previously created file
                    with open(f'{file_path}', "a") as log:
                        wr = csv.writer(log)
                        wr.writerow((seconds, pressure, slope_3, slope_100, slope_s3, humidity))
                i += 1
                if self._stop_sensor:
                    break
            
    def wait_for_filtration(self) -> None:
        """
        Assumes vacuum has already been started. Wait for pressure slope
        to pass threshold and return.

        Args:
            sensors (list): List of sensors to read slopes from.
            exp_name (str): Name of the experiment to store pressures
        """
        done=False
        while True:
            if not done:
                for name in self._exp_names:
                    #Read slopes from file and compare them to threshold
                    df = pd.read_csv(f'{name}')
                    slopes = df.slope_3.values.tolist()
                    slopes_s3 = df.slope_s3.values.tolist()
                    if round(slopes[-1]) >= 65 or round(slopes_s3[-1]) >= 500:
                        self.logger.info(f"Filtration/Transfer in reactionware is done")
                        done = True
                        break
                    else:
                        pass
            else:
                break

    def wait_for_stabilization(self) -> None:
        """
        Waits for pressure to stabilize after applying vaccum

        Args:
            sensors (list): List of sensors to read slopes from.
            exp_name (str): Name of the experiment to store pressures
        """
        done=False
        i=0
        while True:
            if not done:
                for name in self._exp_names:
                    #Read slopes from file and compare them to threshold
                    df = pd.read_csv(f'{name}')
                    slopes = df.slope_3.values.tolist()
                    if -6 < slopes[-1] < 6:
                        i += 1
                        if i > 4:
                            self.logger.info(f"Pressure stabilized, moving to next step")
                            done = True
                            break
                        else:
                            time.sleep(1)
                            pass
                    else:
                        time.sleep(1)
                        pass
            else:
                break

    def wait_for_evaporation(self, solvent:str):
        """
        Evaporate solvent, detecting evaporation completion through slope of
        pressure readings on src and dest cartridges.

        Args:
            sensors (list): List of sensors to read slopes from.
            solvent (str): Solvent being evaporated. Used to get thresholds for
                src and dest pressure slopes.
            exp_name (str): Name of the experiment to store pressures
        """
        self.logger.info("Starting evaporation")

        while True:
            #Read slopes from all sensor files and compare them to threshold
            for name in self._exp_names:
                df = pd.read_csv(f'{name}')
                slopes = df.slope_100.values.tolist()
            
                if self.evaporation_threasholds[solvent][0] <= slopes[-1] <= self.evaporation_threasholds[solvent][1]:
                    # Make sure evaporation is completed
                    time.sleep(1000)
                    self.logger.info(
                        f"Evaporation complete")
                    break
                else:
                    time.sleep(0.1)

    def pulse(
        self,
        wait_time:float,
        pulse_time:float,
        sleep_time:float,
        channel:int) -> None:
        """
        Wait for for reaction completion while tracking pressure sensors. If a
        sudden change in pressure is observed, vacuum will be applied. 

        Args:
            wait time (float): Solvent being evaporated. Used to get thresholds for
                src and dest pressure slopes.
            channel (int): Integer between 1-8. 
        """
        # Define the end time of waiting
        start_time = time.time() 
        end_time = start_time + wait_time 
        end_time_pretty = time.localtime(end_time)
        end_time_pretty_print = time.strftime("%Y-%m-%d %H:%M:%S", end_time_pretty)
        self.logger.info(f"Waiting will be done at approximately {end_time_pretty_print}")

        while round(time.time()) <= round(end_time): 
            # Turn vacuum for 1s to realease pressure in pulses of 30s
            self.switch_vacuum(channel)
            time.sleep(pulse_time)
            self.switch_nitrogen(channel)
            time.sleep(sleep_time)
    
    def pulse_transfer(
        self,
        pulse_time:float,
        sleep_time:float,
        channel:int) -> None:
        """
        Wait for for reaction completion while tracking pressure sensors. If a
        sudden change in pressure is observed, vacuum will be applied. 

        Args:
            wait time (float): Solvent being evaporated. Used to get thresholds for
                src and dest pressure slopes.
            channel (int): Integer between 1-8. 
        """
        done=False
        while True:
            if not done:
                # Apply vacuum pulses to channel
                self.switch_vacuum(channel)
                time.sleep(pulse_time)
                self.switch_nitrogen(channel)
                start_time = time.time() 
                end_time = start_time + sleep_time
                while round(time.time()) <= round(end_time): 
                    # Check if transfer is done after pulses
                    for name in self._exp_names:
                        #Read slopes from file and compare them to threshold
                        df = pd.read_csv(f'{name}')
                        slopes = df.slope_3.values.tolist()
                        if round(slopes[-1]) <= -390:
                            done = True
                            break
                        else:
                            pass
            else:
                self.logger.info(f"Pulse transfer in reactionware is done")
                break

         
    def cooling_unit(self, on:bool = True) -> None:
        """
        Turns on/off recirculation pump. 

        Args:
            on (bool): True/False. Defaults to True. 
        """
        if on:
            self.logger.info(
                f'Starting recirculation pump')
            # Turn on peristaltic pump (CH10 in BB), with 100 PWM
            self.write_pin("CH10", 100)
        else:
            self.logger.info(f'Stopping recirculation pump')
            # Turn off peristaltic pump (CH10 in BB), with 100 PWM
            self.write_pin("CH10", 0)

    def __del__(self) -> None:
        self.client.close()

class ConnectionError(Exception):
    pass


class SimPneumaticController(_SimChemputerEthernetDevice):
    
    def read_pressure(self, channel):
        self.logger.info(f'Reading pressure from {channel}')

    def switch_vacuum(self, channel:int) -> None:
        self.logger.info(f'Switching channel {channel} to vacuum.')

    def switch_nitrogen(self, channel: int) -> None:
        self.logger.info(f'Switching channel {channel} to nitrogen.')

    def switch_empty(self, channel: int, on=True) -> None:
        if on:
            self.logger.info(f'Switching on valve to inert gas line in channel {channel}')
        else:
            self.logger.info(f'Switching off valve to inert gas line in channel {channel}')

    def switch_pump(self, on:bool = True) -> None:
        self.logger.info(f'Switching pump off.')
            
    def monitor_pressure(self, channel:int, sensor_dir:str) -> None:
        self.logger.info(f'Monitoring pressure in channel {channel}')

    def wait_for_filtration(self) -> None:
        self.logger.info(f"Filtration happens")

    def wait_for_evaporation(self, solvent:str):
        self.logger.info(f"Evaporation of {solvent} happens")

    def pulse(
        self,
        wait_time:float,
        pulse_time:float,
        sleep_time:float,
        channel:int
    ) -> None:
        self.logger.info(f"Vacuum pulses")

    def pulse_transfer(
        self,
        pulse_time:float,
        sleep_time:float,
        channel:int) -> None:
        """
        Wait for for reaction completion while tracking pressure sensors. If a
        sudden change in pressure is observed, vacuum will be applied. 

        Args:
            wait time (float): Solvent being evaporated. Used to get thresholds for
                src and dest pressure slopes.
            channel (int): Integer between 1-8. 
        """

        self.logger.info(f"Vacuum pulses transfers")       
    
    def interval_reading(self, interval) -> None:
        """modifies time for reading pressures
        """
        self.logger.info(f"modify readings to {interval}")

    def cooling_unit(self, on:bool = True) -> None:
        if on:
            self.logger.info(f'Starting recirculation pump')
        else:
            self.logger.info(f'Stopping recirculation pump')
    
    def wait_for_stabilization(self) -> None:
        """modifies time for reading pressures
        """
        self.logger.info(f"Wait for pressure stabilization within the cartrdige")

    def switch_stirrer(self, on:bool = True, value:Optional[int]=60) -> None:
        """
        Switches the fan stirrer on for reagants
        Args:
            on (bool): True or False for pump to be on. Defaults to on
        """
        # If on, turn on the fan (CH12 in BB)
        if on:
            self.logger.info(f'Switching stirring ON.')
        else:
            self.logger.info(f'Switching stirring OFF.')
