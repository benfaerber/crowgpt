# Exploratory close-up check

The primary fit put both tips within 10 pixels on 72/90 stills but
underestimated apparent opening angles. Test one extra pass centered
on the midpoint of the two predicted tips. Use a 64 px crop at the
original 224 px model scale and predict finer heatmaps for upper tip,
lower tip and mouth corner. Training patches are centered using only
training-fold point labels with random translation, zoom and rotation.
Test centers always come from the first model trained without the
recording. Keep the eye from the first pass. Report the same endpoints
and count failures without filtering. This check was designed after
seeing the primary results, so it needs a new validation set.
