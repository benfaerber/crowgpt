# Follow up on a two-second shift

At zero delay the two video models rank .775 and .699 within mixed
files using windows that can shift five seconds either way. At **+2 s**
they rank .802 and .783 on the same 12 files. The multiple lags were
diagnostic. This is a reason to check the clock separately. It is
not sufficient grounds to move the labels or choose the best offset.

Read the same −5…+5 s range around *every* eligible annotated second.
Require all positions. Test whether sound level, the video models,
and a generic any-crow score favor the original position. For the
generic score exclude the recordist's entire fold from training. For
the reviewed-begging model do the same. Do not train on these shifted
or newly selected windows. Compare positive scores with their nearby
mean and +2 s. Separate isolated marks without other labeled seconds
in that range, and exclude the 15 earlier mixed recordings for a fresh
check. Estimate uncertainty by recordist. Results can reflect selection
of especially audible examples or long bouts. This test cannot settle
timing for a specific file.
