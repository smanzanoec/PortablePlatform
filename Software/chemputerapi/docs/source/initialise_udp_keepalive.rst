UDP Keepalive Thread (*public function*)
========================================

The devices require a constant keepalive sent *via* UDP. If this keepalive cookie is not received within a certain time frame, the devices reset themselves.

To send the keepalive, an independent thread is spun out by the function below. This function has to be called once at the beginning of any script using the API.

.. autofunction:: Chemputer_Device_API.Chemputer_Device_API.initialise_udp_keepalive
