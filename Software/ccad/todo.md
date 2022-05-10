# TODO list

## Currently developing:

## Top priority

- align filters: add remaining strategies, it's not fully functional yet

## Bugs:

## InputOutput:

## TopInlet:

## Reactor:

- top inlets: check for collisions, for ex if the user doesn't auto_place the
inlets 
- test: make sure creating top inlets is possible (prevent r too small) ->
check for collision if inlets manually placed -> check collisions with
container circle
- addInput: check conflicts
- limit on d_can: d_can can't exceed a certain value. Find this value.

## FilterReactor:

## Assembly:


- align_tops: create "align on highest top" feature
- Assembly (API): render all STLs in threads

- last module of assembly: don't rotate output ? Lock all angles in assembly
except last one ?

## Siphon:

## Double Siphon:

## FloatingFilter:

## Tube connector:

- check if moving the output is possible ?
- conflicts strategy should be determined pseudo-automatically

## Connectors:

- subclass init in subclasses of ConnectorCAD, and use super

- offset optimal: reduce length of I/O to merge siphon/double siphon in walls
- add offset type 'reduced', where offset_in and offset_out is not added to the
length of connector

## General:

- Test what value for fn should be used in production
- adapt fn values for each object (ex: siphon needs lower values)
- calculate volume of matter used
- more logging, everywhere
- add support (bridges) between cartridges

## Tests:

- connectors: test that setting a length too small will set min_l for length
- test: check that external input/output doesn't crash
- simplifyAngle
- connector: checkConnectivity
- connector: test in_io and out_io properties
- doubleSiphon
- FloatingFilter
- FFR: all methods re-implemented from reactor
- tubeConnector
- assembly
- assembly: rendering stl
- assembly: align filters
- assembly: align tops
