"""
(c) 2019 The Cronin Group, University of Glasgow

This class provides all real-life applications of baristabot manifold, 
just wrapping the original class methods.
"""

import os
import logging
from networkx import MultiDiGraph

class ManifoldExecutioner(object):
    """
    Class to interface with SensorHub board
    """

    def __init__(self, graph=MultiDiGraph, simulation=bool, experiment_name=str, output_dir=str):
        """
        Initialiser for the ManifoldExecutioner class

        Args:
            graph (DiGraph): Graph representing the platform
            simulation (bool): Simulation mode
        """
        self.graph = graph
        self.simulation = simulation
        self.exp_name = experiment_name
        self.output_dir = output_dir
        self.logger = logging.getLogger("chempiler")

    def _get_manifold_object(self, node_name):
        """
        Iterates over the graph and looks for the manifold attached to the node
        passed as argument.

        Args:
            node_name (str): Name of a node in the graph

        Returns:
            Name and Object representing the manifold attached to the node.

        Raises:
            KeyError: An error if no manifold is found.
        """
        node_object = self.graph.obj(node_name)
        if hasattr(node_object, "read_pressure"):
            return node_object
        else:
            raise KeyError("ERROR: node {0} has no recognised manifold attached!".format(
                node_name))
    
    def read_pressure(self, manifold: str, channel:int)-> None:
        """
        Brings everything to the vacuum line. Switches on 
        vacuum valce, inert gas valve and pump

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8. 
        """
        manifold_obj = self._get_manifold_object(manifold)
        
        return manifold_obj.read_pressure(channel=channel)

    def switch_vacuum(self, manifold: str, channel:int)-> None:
        """
        Brings everything to the vacuum line. Switches on 
        vacuum valce, inert gas valve and pump

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8. 
        """
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.switch_vacuum(channel=channel)
    
    def switch_nitrogen(self, manifold: str, channel:int)-> None:
        """
        Brings everything back to inert gas line. Switches off 
        vacuum and inert gas valves

        Args:
            channel (int): Channel to turn on/off valves. Integer 1-8. 
        """
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.switch_nitrogen(channel=channel)
  
    def switch_empty(self, manifold: str, channel:int, on: bool = True)-> None:
        """
        Switches inert gas valve to empty line

        Args:
            channel (int): Channel to turn on/off valve. Integer 1-8. 
            on (bool): True or False for pump to be on. Defaults to on
        """
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.switch_empty(channel=channel, on=on)

    def switch_pump(self, manifold: str, on: bool = True)-> None:
        """
        Switches the pump on or off

        Args:
            Manifold (str): Name of the pneumatic system
            on (bool): True or False for pump to be on. Defaults to on
        """
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.switch_pump(on=on)

    def switch_stirrer(self, manifold: str, on: bool = True)-> None:
        """
        Switches the pump on or off

        Args:
            Manifold (str): Name of the pneumatic system
            on (bool): True or False for pump to be on. Defaults to on
        """
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.switch_stirrer(on=on)
        
    def monitor_pressure(self, manifold:str, channel:int) -> None:
        """
        Monitor pressure in the specified channel as a background process

        Args:
            manifold (str): Name of pneumatic system
            channel (int): Channel to monitor pressure on. Integer from 1-8.
        """
        manifold_obj = self._get_manifold_object(manifold)
        
        # Sensor folder path 
        sensor_dir = os.path.join(self.output_dir, "log_pressures", self.exp_name)
        os.makedirs(sensor_dir, exist_ok=True)

        manifold_obj.monitor_pressure(channel=channel, sensor_dir=sensor_dir)

    def wait_for_filtration(self, manifold:str, sensors:list) -> None:
        """
        Assumes vacuum has already been started. Wait for pressure slope
        to pass threshold and return.

        Args:
            sensors (list): List of sensors to read slopes from.
            exp_name (str): Name of the experiment to store pressures
        """
        self.logger.info(f"Reading pressures in sensors: {sensors}...")
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.wait_for_filtration()

    def wait_for_stabilization(self, manifold:str) -> None:
        """
        Waits until pressure is stabilized within the monolith

        Args:
            sensors (list): List of sensors to read slopes from.
            exp_name (str): Name of the experiment to store pressures
        """
        self.logger.info(f"Waiting for pressure to be stabilized")
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.wait_for_stabilization()

    def wait_for_evaporation(self, manifold:str, sensors:list, solvent:str) -> None:
        """
        Evaporate solvent, detecting evaporation completion through slope of
        pressure readings on src and dest cartridges.

        Args:
            sensors (list): List of sensors to read slopes from.
            solvent (str): Solvent being evaporated. Used to get thresholds for
                src and dest pressure slopes.
            exp_name (str): Name of the experiment to store pressures
        """
        self.logger.debug(f"Monitoring pressure for evaporation in channels {sensors}")

        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.evaporate(solvent=solvent)

    def cooling_unit(self, manifold:str, on:bool = True):
        """
        Starts the peristaltic pump to move the liquid around the cold

        Args:
            manifold (str): Pneumatic obj name
        """
        self.logger.debug("Start/Stop cooling process")
        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.cooling_unit(on=on)
        
    def pulse(
        self,
        manifold:str,
        wait_time:float,
        pulse_time: float,
        sleep_time: float,
        channel:int
    ) -> None:
        """
        Starts vaccuum in the selected cartridge

        Args:
            manifold (str): Pnaumatic obj name
            wait_time (float): time needed to dry the sample
            sensors (list): List of sensors used to monitor pressure
            node_name (str): Name of the cartridge 
            
        """
        self.logger.debug(f"Pulsing vacuum for {wait_time}")

        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.pulse(
            wait_time=wait_time,
            pulse_time=pulse_time,
            sleep_time=sleep_time,
            channel=channel)

    def pulse_transfer(
        self,
        manifold: str,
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
        self.logger.debug(f"Pulsing vacuum transfer")

        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.pulse_transfer(
            pulse_time=pulse_time,
            sleep_time=sleep_time,
            channel=channel)


    def interval_reading(self, manifold:str, interval:int) -> None:
        """
        Stops pressure reading

        Args:
            manifold (str): Pnaumatic obj name
            
        """
        self.logger.debug(f"Stoping sensors")

        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.interval_reading(interval)
            
    def stop_sensors(self, manifold:str) -> None:
        """
        Stops pressure reading

        Args:
            manifold (str): Pnaumatic obj name
            
        """
        self.logger.debug(f"Stoping sensors")

        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.stop_sensors()

    def restart_sensors(self, manifold:str) -> None:
        """
        Stops pressure reading

        Args:
            manifold (str): Pnaumatic obj name
            
        """
        self.logger.debug(f"Stoping sensors")

        manifold_obj = self._get_manifold_object(manifold)
        manifold_obj.restart_sensors()

        # manifold = None

        # for node in self.graph.nodes():
        #     node_obj = self.graph.obj(node)
        #     if hasattr(node_obj, "read_pressure"):
        #         manifold = node_obj
        
        # if manifold:
        #     return manifold
        # else:
        #     raise KeyError("ERROR: node has no recognised manifold attached!")