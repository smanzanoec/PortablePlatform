Chemputer Pump Class (*public class*)
=====================================

Pumps are controlled through this class. It is instantiated like so:

.. code-block:: python
   :linenos:

    from Chemputer_Device_API.Chemputer_Device_API import (
        initialise_udp_keepalive,
        ChemputerPump,
    )

    initialise_udp_keepalive()
    pump = ChemputerPump("192.168.1.10", "Solvent pump")

The call to :doc:`initialise_udp_keepalive() <initialise_udp_keepalive>` only needs to be made once at the beginning of the script. Multiple pumps and valves can the be instantiated and used.

.. autoclass:: Chemputer_Device_API.Chemputer_Device_API.ChemputerPump
    :members:
    :inherited-members:
