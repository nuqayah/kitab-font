all: Kitab-Regular.ttf Kitab-Bold.ttf

%.ttf: %.sfd lellah.fea
	@echo " FF	$@"
	@fontforge -quiet -lang=py -script build.py $< $(*F).tmp.ttf lellah.fea
	@echo " TTX	$@"
	@uv run -q ttx -q -o $(*F).tmp.ttx $(*F).tmp.ttf && rm $(*F).tmp.ttf
	@uv run -q ttx -q -o $@ $(*F).tmp.ttx && rm $(*F).tmp.ttx

.PHONY: semibold
semibold: Kitab-SemiBold.ttf

Kitab-SemiBold.ttf: Kitab-Regular.ttf Kitab-Bold.ttf subset.mjs $(wildcard tools/semibold/*.py)
	@echo " SB	$@"
	@uv run -q tools/semibold/baseline.py > /dev/null
	@uv run -q tools/semibold/fix.py
	@uv run -q tools/semibold/build.py 540 2>&1 | grep -v FFTM
	@uv run -q tools/semibold/verify.py
	@uv run -q tools/semibold/slim.py build/semibold/Kitab-SemiBold.ttf $@
