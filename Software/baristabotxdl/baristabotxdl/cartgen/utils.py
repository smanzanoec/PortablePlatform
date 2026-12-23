def add_vacuum_inlet_to_reactor(reactor):
    reactor.addInputPercentage("vacuum_input", 4.5)
    return reactor
