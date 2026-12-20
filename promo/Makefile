.PHONY: help install dev build build-public deploy deploy-dry login typecheck clean ensure-bundle stats stats-check credits accents more-maps findings traffic video video-final video-stills video-explainer video-feature video-feature-script video-owl video-owl-script

# node/npm are nvm lazy-load *zsh functions*, so they don't exist in make's
# /bin/sh. Resolve nvm's default version and put it first on PATH, the same way
# dashboard/Makefile does.
NVM_DIR ?= $(HOME)/.nvm
NODE_ALIAS := $(shell cat $(NVM_DIR)/alias/default 2>/dev/null)
NODE_BIN := $(shell ls -d $(NVM_DIR)/versions/node/v$(NODE_ALIAS)*/bin 2>/dev/null | sort -V | tail -1)
export PATH := $(if $(NODE_BIN),$(NODE_BIN):)$(PATH)

# Where `npm run build` writes, so `make field` can tell whether it needs to.
BUNDLE = ../fieldserver/src/fieldserver/static/promo/index.html

help:
	@echo "CrowGPT promo site"
	@echo "  make dev        Vite dev server on :5174"
	@echo "  make build        Build into the field server's static/, served at :5100/promo"
	@echo "  make build-public Build for crowgpt.org (rooted at /) into promo/dist"
	@echo "  make deploy       Typecheck, build, and publish to crowgpt.org"
	@echo "  make deploy-dry   Everything deploy does, except the upload"
	@echo "  make login        One-time Cloudflare browser login for wrangler"
	@echo "  make typecheck    tsc --noEmit"
	@echo "  make stats        Refresh stats.json from the field server and corpus"
	@echo "  make stats-check  Report stale figures without writing (exit 1 if any)"
	@echo "  make credits      Rebuild public/credits.json from the corpus"
	@echo "  make accents      Rebuild the Accents page's map and its six example clips from experiments 0326 to 0621, and check its figures"
	@echo "  make findings     Check the Findings page's figures against the experiments they came from (exit 1 if one drifted)"
	@echo "  make traffic      Last week of crowgpt.org traffic from Cloudflare, humans split from bots"
	@echo "  make video        Render the 3D film as a 540p draft into data/video (needs Blender 4.5 LTS)"
	@echo "  make video-final  The same film at 1080p"
	@echo "  make video-stills Six frames across the film, FRAMES=1,60,... to choose"
	@echo "  make video-explainer  The explainer of the whole project; QUALITY=preview (minutes) or final (1080p)"
	@echo "  make video-feature    The six-minute narrated film; QUALITY and NARRATION as for the explainer, SCRATCH=1 for a synthetic voice"
	@echo "  make video-feature-script  Its narration, with the time each line starts"
	@echo "  make video-owl        The owl-versus-hawk film, standalone; QUALITY, NARRATION and SCRATCH as for the feature"
	@echo "  make video-owl-script Its narration, with the time each line starts"

node_modules:
	npm install

install: node_modules

dev: node_modules
	npm run dev

build: node_modules
	npm run build

# The upload for the public host. Separate output directory on purpose: the two
# builds differ only in base path, and overwriting the field server's copy with
# a root-rooted one would break /promo without any error to notice it by.
build-public: node_modules
	PROMO_PUBLIC=1 npm run build
	@echo
	@echo "Built promo/dist for crowgpt.org. Upload that folder."

# Build only if the bundle is missing — `make field` calls this on every start
# and a full rebuild each time would add seconds to something run constantly.
$(BUNDLE): node_modules
	npm run build

ensure-bundle: $(BUNDLE)

typecheck: node_modules
	npm run typecheck

# ---- the numbers ----------------------------------------------------------
#
# Every figure the page prints lives in stats.json, and the page reads it at
# build time — so refreshing the numbers is these two commands and a rebuild,
# not an edit in five places. Credits first: the recording tally on the front
# page is counted out of credits.json.
stats: credits
	python3 tools/build_stats.py

stats-check:
	python3 tools/build_stats.py --check

credits:
	python3 tools/build_credits.py

# The Accents page's map and its one made clip. The exporter reads experiment
# 0331's cached measurements and exits 1 if an accent.* figure in stats.json no
# longer matches the experiments' result files. The clip is the hero caw raised
# by the size of the gap, so the two players differ in nothing else.
CROWGPT_PYTHON = ../crowgpt/.venv/bin/python
ACCENT_CLIP = src/assets/accents/caw-raised.mp3
ACCENT_RATIO = 1.078

accents:
	$(CROWGPT_PYTHON) tools/build_accents.py
	mkdir -p $(dir $(ACCENT_CLIP))
	ffmpeg -loglevel error -y -i src/assets/calls/call.mp3 \
		-af "asetrate=44100*$(ACCENT_RATIO),aresample=44100,atempo=1/$(ACCENT_RATIO)" \
		-ac 1 -b:a 96k $(ACCENT_CLIP)

more-maps:
	../pipelines/representation/.venv-birdnet/bin/python tools/build_more_maps.py
	../pipelines/representation/.venv-birdnet/bin/python tools/build_region_clips.py

# The Findings page's figures are typed into stats.json by hand. This reads each
# one back out of the experiment it came from and fails if any has drifted.
findings:
	$(CROWGPT_PYTHON) tools/check_findings.py

# Who visited. Needs CLOUDFLARE_API_TOKEN in fieldserver/instance/secrets.env;
# eight days of retention on the free plan, so pull within a week of a push.
DAYS ?= 7
traffic:
	python3 tools/traffic.py --days $(DAYS)

clean:
	trash-put ../fieldserver/src/fieldserver/static/promo 2>/dev/null || true

# ---- publishing -----------------------------------------------------------
#
# One-time, opens a browser. Wrangler keeps the token afterwards, so the deploy
# targets below never prompt again.
login:
	npx wrangler login

# Typecheck and rebuild before every publish, always. The build is fast and the
# alternative is shipping whatever happened to be in dist/ — which, after a
# session of editing, is exactly the wrong thing to find out from the live site.
deploy: node_modules typecheck build-public
	npx wrangler deploy
	@echo
	@echo "Live at https://crowgpt.org — hard-reload to see it past the CDN cache."

# Same path, stopping short of the upload. Use it to check the config and see
# the file list wrangler would send.
deploy-dry: node_modules typecheck build-public
	npx wrangler deploy --dry-run

# The 3D film. CPU only (Cycles), so it never competes with a training run for
# the card. BLENDER=/path/to/blender if it is not on PATH.
FRAMES ?= 1,60,120,200,300,480
# The system python: it has fonttools, which the brand font's woff2 needs.
VIDEO_PYTHON ?= /usr/bin/python3

video:
	$(VIDEO_PYTHON) video/render.py --quality draft

video-final:
	$(VIDEO_PYTHON) video/render.py --quality final

video-stills:
	$(VIDEO_PYTHON) video/render.py --quality draft --stills $(FRAMES)

# The explainer. Same script, FILM=explainer; QUALITY=preview is EEVEE, final is 1080p.
# NARRATION=/path/to.wav lays a voice recording over it.
QUALITY ?= draft

video-explainer:
	$(VIDEO_PYTHON) video/render.py --film explainer --quality $(QUALITY) $(if $(NARRATION),--narration $(NARRATION))

# The feature: six minutes, timed from its own narration (video/film/screenplay.py).
video-feature:
	$(VIDEO_PYTHON) video/render.py --film feature --quality $(QUALITY) $(if $(NARRATION),--narration $(NARRATION)) $(if $(SCRATCH),--scratch-voice)

video-feature-script:
	@$(VIDEO_PYTHON) video/render.py --film feature --script

# Owl mobs against hawk mobs, and what experiments 0102-0113 say about why (video/film/owl_screenplay.py).
video-owl:
	$(VIDEO_PYTHON) video/render.py --film owl --quality $(QUALITY) $(if $(NARRATION),--narration $(NARRATION)) $(if $(SCRATCH),--scratch-voice)

video-owl-script:
	@$(VIDEO_PYTHON) video/render.py --film owl --script
