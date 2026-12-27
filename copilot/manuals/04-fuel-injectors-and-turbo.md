# Demo Manual — Fuel System, Injectors and Turbocharger (NAUTILUS EDGE simulator profile)

> DEMO CORPUS: synthetic excerpts written for the NAUTILUS EDGE simulation. Not an OEM manual — replace with the vessel's official manuals before any operational use.

## Fuel consumption rising / smoke under load

Rising specific fuel consumption (SFC) at the same load, together with smoke, points to the air/fuel path rather than the hull: fouled or leaking injectors, a fouled turbocharger compressor or charge-air cooler, excessive back pressure from a fouled exhaust, or hull/propeller fouling raising the required power. In the physics twin, wear and injector degradation raise fuel flow by more than 25% at the same telegraph setting, and propeller fouling raises load demand along the cubic propeller law.

To separate causes: compare fuel per shaft power (SFC) with fuel per nautical mile. If SFC is normal but consumption per mile is up, suspect hull or propeller fouling. If SFC itself is up, suspect injectors, turbocharger, valve timing, or compression. Check air filter restriction and charge-air pressure before condemning injectors.

## Injector degradation

Degraded injectors atomise poorly: combustion becomes late and incomplete, exhaust temperature rises on the affected cylinder, smoke increases, and fuel consumption climbs. Cylinder-to-cylinder exhaust temperature spread is the classic onboard indicator — one cold cylinder suggests a dead or weak injector; one hot cylinder suggests late burning from a dripping or poorly atomising nozzle. Confirm with a cylinder pressure balance test where available. In the twin this is the injector_degradation fault knob.

## Turbocharger lag and boost problems

A turbocharger takes time to spool: after a telegraph increase, boost rises over several seconds while the governor limits fuel to avoid smoke (the excess-air, or lambda, limit). Low steady boost with smoke points to a fouled compressor, fouled turbine, leaking charge-air cooler, or high exhaust back pressure. Boost that oscillates suggests surging — check air filter condition and cooler fouling. Rising bearing noise or oil in the compressor housing are late warnings; act on earlier trend data (boost pressure falling at constant load).

## Propeller and hull fouling

A fouled propeller absorbs more power at a given speed and a fouled hull needs more power for a given speed; both move the operating point so the engine works harder for the same ship speed. Signs: rising rpm and fuel for the same speed through water, or falling speed at the same rpm. In the physics twin, prop_fouling raises the propeller torque coefficient, so the cubic-law operating point shifts to higher load. Cleaning restores the baseline; track SFC and speed/rpm ratio over weeks to spot the drift early.
