# Demo Manual — Marine Diesel Engine: Cooling and Temperature (NAUTILUS EDGE simulator profile)

> DEMO CORPUS: synthetic excerpts written for the NAUTILUS EDGE simulation. Thresholds match the simulator twin (TEMP_HIGH above 95 °C). Not an OEM manual — replace with the vessel's official manuals before any operational use.

## Coolant temperature high (TEMP_HIGH)

In the simulator profile, a TEMP_HIGH advisory alarm is raised when coolant temperature exceeds 95 °C. The most common causes in order of likelihood are: low coolant level or a coolant leak, a failed or slipping coolant pump, a blocked or fouled heat exchanger / keel cooler, a thermostat stuck closed, and sustained overload beyond the engine's rated power.

To check: confirm the reading on the independent temperature gauge before acting, because a drifting temperature sensor can report high values that the engine does not actually have. Inspect the coolant expansion tank level and look for visible leaks at hoses and joints. Check that the raw-water or keel-cooling flow is present. Compare the temperature trend with engine load: temperature that rises only with load points to fouling or overload, while temperature that climbs at all loads points to a pump, thermostat or level problem.

Advisory actions: reduce load gradually and monitor the trend, clean or de-foul the cooler at the next safe opportunity, and top up coolant only when the engine is cool. Do not open a pressurised cooling system hot. Record the trend in the engine log so the next watch can see whether the temperature is stable, rising, or recovered.

## Slowly rising temperature trend

A slow upward drift of a few degrees over days or weeks, without any single overload event, is the classic signature of fouling: scale inside the heat exchanger, marine growth on a keel cooler, or a partially blocked filter. In the physics twin this parameter is exposed as cooling_fouling, which raises steady-state coolant temperature by roughly 15 °C at full fouling.

Check the raw-water pressure and flow indicators for signs of restriction. Inspect the sea chest and strainer for debris after heavy weather. Compare running temperature against the baseline recorded at commissioning for the same load and ambient conditions. Plan a cooler cleaning and inspection at the next port call if the trend continues.

## Thermostat and temperature regulation

The thermostat regulates coolant temperature by bypassing the cooler until the engine reaches operating temperature. A thermostat stuck open causes slow warm-up and low running temperature; stuck closed it causes rapid overheating under load. If coolant temperature cycles wildly between low and alarm values, suspect the thermostat or a faulty temperature sender before suspecting the engine itself.

## Temperature sensor faults

A temperature reading that is frozen, jumps instantly, or disagrees with a second independent sensor is most likely a sensor or wiring fault, not an engine fault. In the twin, a disconnected sensor reports the -999 sentinel value and health drops to zero. Cross-check with the independent gauge and with oil temperature trends before reducing power on suspicion alone.
