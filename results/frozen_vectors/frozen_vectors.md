# Frozen test vectors

Files in `rtl/frozen_vectors/`; checked by `rtl/frozen_vectors.py`.

- SHA-256 of the four files match `SHA256SUMS`: yes
- Classifier: 9,780 clock cycles (9,081 valid outputs); the cycle-accurate model reproduces the stored response with 0 mismatches
- Re-centring: 8,014 points, 41 loads, 97 updates, 138 stored responses (1 with the overflow flag set); the bit-exact model reproduces them with 0 mismatches
