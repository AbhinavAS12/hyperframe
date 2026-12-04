# Burj Residence edit

Re-edit of the Burj Residence clip ("Sequence 01.mp4") to match the reference reel.

- Footage slowed 1.37x (7.34s -> 10.07s) to fit the reference audio, 30fps, 1080x1920
- Audio: reference track, unchanged
- Text: "<N> problems" countdown 98 -> 0, timing sampled from the reference every 0.1s (Montserrat SemiBold)
- Grade: grade.cube (Lab colour transfer toward the reference) followed by:
  `lut3d=work/grade.cube,colorbalance=rs=0.04:gs=-0.01:bs=-0.05:rm=0.08:gm=-0.01:bm=-0.08:rh=0.06:gh=0.0:bh=-0.05,huesaturation=hue=12:saturation=-0.4:colors=c+g,eq=saturation=0.88:contrast=0.95:gamma=1.04`

Output: renders/burj-residence_graded.mp4
