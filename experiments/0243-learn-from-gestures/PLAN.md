# Can silent video teach a sound distinction?

An acoustic model trained **solely** on what birds do on video offers
a reverse transfer test. Use the two contrasts specified in 0242 on
the original 0238 clips, then test whether sound alone generalizes
to previously reviewed *vocal* types on recordings from other sources.
Train without using any sound-based identity, behavior or call label.
Pretrained BirdNET features are common to earlier tests. The decision
to test these two models came after seeing the video results in 0242,
before scoring them on the audio cases. No fitting on any audio-only
labels for these models.

Each difference uses the mean unit-length feature vector inside
active displays minus its counterpart in inactive periods of the same
video. Average first by clip, then by uploader. The second version
pairs windows within 1 dB as in 0239, retaining at least four distinct
patches per class. Project held-out unit vectors onto each normalized
difference. No acoustic threshold or species filter.

Primary test per model. Among the 15 audio files of the 0242 audit
that contain both begging and other *calls*, is the mean within-file
rank above .5? Use a one-sided sign-flip test on recordist averages
of rank minus .5, Holm across two. Include sign tests, bootstrap
intervals, other alarm or rattle examples, no-crow controls, same
recordist, within-file single-caller and within 1 dB. On the independent
0236 marked series show same juvenile comparisons, adult calls and the
matched Hooded Crow cases, plus the seasonal draw. If both pass, the
contrast against other vocalizations matters. A video-trained association
may still be detecting age or source distance. Low performance with
the same bird would limit the claim. Treat all auxiliary tests as
descriptive. Show level alone and a random-label control.
