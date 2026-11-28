# Backlog

## Next

- SemiBold: proof mark positioning on a larger Quranic corpus at wght 540, and test in browsers. See `docs/semibold.md`.
- Allah ligature, the two vocalized forms still unligated (`lellah.fea`):
  - فَلِلَّهِ (12× in Quran+Jalalayn): `uni0641064406440647` has only base anchors, so the fatha on fa and the kasra on lam would collide. It needs per-component (`liga`) anchors before a rule can skip those marks.
  - لِّلَّهِ (14×): the first lam carries shadda+kasra (kept separate since a387b61), and a plain shadda blocks the rule. The ligature would have to absorb or redraw the first lam's shadda.
