# Frozen test vectors through the RTL

Icarus Verilog, RTL simulation (not the board); stimulus from `rtl/frozen_vectors/`.

- Classifier (`rtl/discriminator.v`): 9,780 clock cycles, response differs from the stored one in 0 lines
- Re-centring (`rtl/recentre.v`): 8,014 points, 41 loads, 138 stored responses, 0 mismatches (including any X or hang line)
