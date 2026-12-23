# !/usr/bin/env python
"""
"pump_random_test" -- Stress test for Chemputer pumps
=====================================================

.. module:: pump_random_test
   :platform: Unix, Windows
   :synopsis: Moves a pump to random volumes at random speeds.
.. moduleauthor:: Sebastian Steiner <s.steiner.1@research.gla.ac.uk>

(c) 2018 The Cronin Group, University of Glasgow.
This work is licensed under BSD 3-clause.

This test moves a pump to random absolute volumes at random speeds. It never
moves the pump back to home, so positioning inaccuracies will add up and become
apparent. The duration of the moves is estimated so the user can work out if a
slow move is still ongoing, or if something has gone tits up.

For style guide used see http://xkcd.com/1513/
"""

import inspect
import logging
import os
from random import SystemRandom
from time import sleep

from ChemputerAPI.Chemputer_Device_API import ChemputerPump, initialise_udp_keepalive

ip_ending = 44
rng = SystemRandom()

# start UDP keepalive and instantiate pump
initialise_udp_keepalive(("192.168.255.255", 3000))
sleep(0.1)
p = ChemputerPump(address=f"192.168.1.{ip_ending}", name="test")

# set up logging
HERE = os.path.dirname(os.path.abspath(inspect.getfile(inspect.currentframe())))
fh = logging.FileHandler(
    filename=os.path.join(HERE, "log_files", f"pump_{ip_ending}_test.txt")
)
fh.setLevel(logging.DEBUG)
formatter = logging.Formatter("%(asctime)s ; %(message)s")
fh.setFormatter(formatter)
p.logger.addHandler(fh)

# make pump ready
p.read_errors()
p.clear_errors()
p.read_errors()
sleep(0.1)
p.move_to_home(50)
p.wait_until_ready()

# initialise variables
old_pos = 0
old_speed = 0
no_of_moves = 0

# run until further notice
while True:
    while True:  # work out new target volume
        new_pos = rng.uniform(0.5, 10)

        # check if new volume is more than half a millilitre away from the old
        # volume to avoid infinitesimal moves
        if new_pos != old_pos and (
            (new_pos - old_pos) < -0.5 or (new_pos - old_pos) > 0.5
        ):
            move_volume = abs(old_pos - new_pos)
            old_pos = new_pos
            break

    while True:  # work out new speed
        new_speed = rng.uniform(0.1, 50)

        # make sure new speed is different from old speed
        if new_speed != old_speed:
            old_speed = new_speed
            break

    no_of_moves += 1
    estimated_duration = (move_volume / new_speed) * 60
    p.logger.info(
        f"Move Nr. {no_of_moves}: Pump is moving to {new_pos}uL at "
        f"{new_speed}uL/min which is going to take approx. "
        f"{estimated_duration:.1f} seconds"
    )
    p.move_absolute(new_pos, new_speed)
    p.wait_until_ready()
