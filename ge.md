markdown_content = """# MIT Stop-Rotor Project Context

## Vehicle Architecture
**1x Main Lifting Surface (Stop-Rotor):**
- Mounted on a 1-axis gimbal ($\\pm 20^\\circ$ pitch in the XZ plane).
- Acts as the primary lifting rotor in Multicopter (MC) mode.
- Decelerates passively to 0 RPM when torque is applied during transition.
- Locks to become a wing for Fixed-Wing (FW) flight.

**2x Side Aux Rotors (Left & Right):**
- Mounted on rotary servos.
- Thrust vectors in the XZ plane (Pitch forward/back).
- Provide hover stabilization, transition lift, and forward thrust in FW mode.

**1x Rear Aux Rotor (Tail):**
- Mounted straight back.
- Thrust vectors in the YZ plane (Roll left/right).
- Provides pitch/yaw control and tail lift.

## Flight Architecture Strategy
- **Transition Method:** Stationary Morph. The vehicle hovers in place while the main rotor stops.
- **Phase 1 (Rotorborne):** All 4 rotors provide lift.
- **Phase 2 (Stationary Morph):** Main rotor stops. 3 aux rotors spool up to hold 100% of the vehicle weight in hover.
- **Phase 3 (Wingborne Acceleration):** Side aux rotors vector forward for $V_x$. Lift transfers to the main wing as dynamic pressure ($q$) increases.

## Simulink Control Logic
- **Inputs:** RC_BUS, STATUS_BUS, KIN_BUS, SETPOINTS_BUS
- **State Machine:** Evaluates a 3-position switch to dictate Phase 1, Phase 2, or Phase 3, ensuring safe payload handoffs before vectoring thrust.
"""
with open("stop_rotor_context.md", "w") as f:
    f.write(markdown_content)