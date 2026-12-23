# XDL 1.5 Release Notes

XDL 1.5 comes with several new features, as well as some syntax changes.

## New Features

### Sensor monitoring and conditional iteration in `Repeat`
The `Repeat` step was originally conceived as a mechanism for executing a sequence of steps  a fixed number of times. This use case is still fully supported in XDL 1.5.

```xml
<!-- Do the following 3 times -->
<Repeat repeats="3">
    <!-- sequence of steps -->
</Repeat>
```

In XDL 1.5, loops can be terminated by monitoring steps, as shown below.  
```xml
<Hardware>
    <Component name="reactor_1" type="reactor"/>
</Hardware>

<Procedure>
  <Repeat>
    <Add reagent="water" vessel="reactor_1" amount="5 mL"/>
    <Monitor target="reactor" quantity="temperature" min="40 °C" />
    <Add reagent="ether" vessel="reactor" amount="5 mL"/>
  </Repeat>
</Procedure>
  ```

Here `target` is the hardware component in which the measurement takes place, _e.g._ a reactor, `quantity` is what is being measured, _e.g._ `temperature`. Iteration is terminated when a measurement is above `max` or below the `min`.
  
The example above will add water and measure the temperature. If the temperature is below 40 °C it will add ether and exit the loop. If the measured temperature is above 40 °C, it will add ether and start the next loop iteration, adding water, and measuring again. It will continue to execute these three steps until the measurement is below 40 °C (crossing the min limit of 40 °C), at which point it will still add the ether, before exiting the loop and continue with other steps.

**Note:** When multiple `Monitor` steps are placed within the same loop, the current implementation terminates the loop if any of the `Monitor` steps reach their termination condition. This behaviour is subject to change. 

### Iteration over reagents and hardware in `Repeat`

In XDL 1.5, you can iterate over all reagents or hardware components matching a given specification. For example, the following adds each compound specified as acids (matched using the `role` attribute, but any other attribute can also be used) to `reactor`.
```xml
<Synthesis>
  <Reagents>
    <Reagent name="H2SO4" role="acid"/>
    <Reagent name="acetic_acid" role="acid"/>
    <Reagent name="phosphoric_acid" role="acid"/>
    <Reagent name="ammonia" role="base"/>
    <Reagent name="sodium_hydroxide" role="base" solid="True"/>
    <Reagent name="hydrazine" role="base"/>
  </Reagents>

  <Procedure>
    <Repeat rx.role="acid">
      <Add reagent="rx" vessel="reactor" amount="5 mL"/>
    </Repeat>
  </Procedure>
</Synthesis>
```

The identifier `rx` above is called a _loop variable_, constructed using the general syntax `<variable name>.<attribute> = <value>`, _e.g._ `my_vessel.type = "reactor"` matches all reactors. The special attribute `kind` can be used to match all reagents `my_var.kind = "Reagent"` or all hardware `my_var.kind = "Hardware"` if needed.

**Note:** It is currently illegal to declare both `repeats` and loop variables within the same `<Repeat>` tag, because there hasn't been a clear consensus about the correct behaviour in this case.

```xml
<!-- This is illegal; either specify repeats or a loop variable -->
<Repeat rx.role="acid" repeats="4">
    <Add reagent="rx" vessel="reactor" amount="5 mL"/>
</Repeat>
```

You can use multiple loop variables in the same repeat step. In this case all loop variables will advance in each iteration, similar to using the Python `zip` iterator, stopping as soon as the first variable is exhausted. The following will only run once, as there is only one solid reagent.

```xml
<Repeat rx1.role="acid" rx2.solid="True">
  <Add reagent="rx1" vessel="reactor" amount="1 eq"/>
  <Add reagent="rx2" vessel="reactor" amount="1.5 eq"/>
</Repeat>
```

In contrast, by nesting loops in the following example, the loop will be executed nine times  (3 acids x 3 bases).

```xml
<Repeat r_acid.role="acid" >
  <Repeat r_base.role="base">
    <Add reagent="r_acid" vessel="reactor" amount="5 mL"/>
    <Add reagent="r_base" vessel="reactor" amount="5 mL"/>
  </Repeat>
</Repeat>
```

 Hardware attributes can also be used for matching in combination with reagent variables, as shown below.

```xml
<Hardware>
  <Component name="reactor_1" type="reactor"/>
  <Component name="reactor_2" type="reactor"/>
</Hardware>

<Procedure>
  <!-- Will add to each of 2 reactors each of 3 acid = 6 iterations -->
  <Repeat rv.type="reactor" >
    <Repeat rx.role="acid">
      <Add reagent="rx" vessel="rv" amount="5 mL"/>
    </Repeat>
  </Repeat>
</Procedure>
```

### Implementation changes
#### Tracing

A _Tracer_ can be used to keep track of the exact sequence of steps executed, as shown below.

```python
x = XDL(xdl=xdl_file, platform=ChemputerPlatform)
tracer = []
x.prepare_for_execution(graph_file=graph_file)
x.execute(chempiler, tracer=tracer)
# tracer will contain the exact tree of steps executed
```

The resulting `tracer` object will be a list of `(step_type, props)` tuples where `props` is a dict of all properties of that step, including any substeps/children.

Finally, you can use the tracer_tester (found in `xdl/xdl/utils/tracer.py`) to confirm that a certain sequence of steps with required properties has happened during a reaction:
```python
tracer = []
generic_chempiler_test(xdl_file=xdl_file, graph_file=graph_file, tracer=tracer)
test_list = [
    ("Add", {"vessel": "buffer_flask", "reagent": "ether"}),
    ("Add", {"vessel": "buffer_flask2", "reagent": "ether"}),
    ("Add", {"vessel": "buffer_flask", "reagent": "water"}),
    ("Add", {"vessel": "buffer_flask2", "reagent": "water"})
]
tracer_tester(tracer, test_list)
```


## Syntax Changes
### Simplified parameter use syntax

In previous versions of the code, the prefix 'param.' could be used to annotate properties whose values are supplied by a ``Parameter`` object.

This syntax is still supported but we have deprecated this syntax in XDL1.5 and the 'param.' prefix is no longer required. 

As before, the values for specific properties in a ``Step`` can be replaced by a parameter value.

The value for these properties must match the ``id`` of their target ``Parameter`` object. The ``type`` property in the parameter must match the type of attribute that the parameter value is being used for.

For example, to use a parameter which has ``type='volume'`` and an ``id='solvent_volume'`` for the ``volume`` attribute in an ``Add`` Step, with the previous syntax:

```xml
   <Add
      vessel='reactor'
      reagent='solvent'
      param.volume='solvent_volume'
   />
```

and with the new syntax:

```xml
   <Add
      vessel='reactor'
      reagent='solvent'
      volume='solvent_volume'
   />
```

### New steps

- `<Monitor target="..." quantity="..." min="..." max="..."/>`
Either or both of `min` and `max` can be specified.

## Known issues
- Currently, only one matching clause can be added for each loop variable, meaning the following is not supported. In the 1.6 release multiple matching clauses will be defined to act like logical **and**, _i.e._ the following will match solid reagents that have the substrate role set.
```xml
<Repeat rx.role="substrate" rx.solid="True">
</Repeat>
```

- You can have multiple Monitor steps within the same Repeat step. However currently the Repeat will stop looping the moment *one* of the Monitor steps crosses a limit. In other words, there is an "or" connection between the monitor steps. That is however not the planned intended behaviour. In a future update we will make sure that the Repeat will stop looping when *all* monitor steps within a Repeat step cross their limit, connecting them with "and" instead. For the sake of backwards compatibility we therefore **advise against** depending on the current behaviour.

- The list of steps that is executed is now dependent on the measurements that take place during the reaction. In particular, it is not determined from the beginning. Therefore, the .xdlexe file will no longer give an accurate log of all the executed steps of a .xdl file anymore. Please use the tracer if you wish to have a list of steps that have been executed.