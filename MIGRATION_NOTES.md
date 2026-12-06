# Migration notes

## Status (2026-12-06)

Resolved since the import:
- 21 of the 23 titles derived from URLs replaced with the pages' real titles.
- OSGym: the code repository was removed, so the entry now links the paper (arXiv 2511.11672).
- "Cursor for Minecraft": the real link is Steve (github.com/YuvDwi/Steve), added under Games.
- "Protein Diffusion Models as Statistical Potentials" pointed at github.com/AI-Universeity/AI-Track (now this repository); it now links the bioRxiv paper.
- Four wiki blocks held two unrelated links under one title; the second link of each is now its own entry: Hunyuan3D 2.1, kernel-oagi, T5Gemma 2, and Goodfire's "Interpreting Inkling 2 Mini".
- The first enrichment found 41 renamed repositories; 5 of them now share a URL with another entry and were merged (old URLs kept in `alt_urls`).
- Link check: four pages that moved now point to their stable homes (OpenAI Cookbook, and the arXiv papers for The Trojan Knowledge, CLTR's scheming report and FluidGym).

Marked dead, with a note on each entry: math-inc/OpenGauss, AI-Universeity/Books, the alphaXiv State of the Art page, a notebook in the InstaDeepAI/ntv3 Space, and the "A short note on optimizing NNs" blog post.

Still open (run `python scripts/validate.py` to list them):
- 2 titles to confirm: a LinkedIn post that cannot be fetched, and a dunya.com gallery whose title was restored from its URL.
- A few sites failed the link check with connection or certificate errors (blog.litefold.ai, devlogs.xyz, open-evals.com, teichai.com, mkmol.sh); the weekly check will show whether that lasts.

The rest of this file is the original import log.

Migrated 1198 unique links from 81 wiki pages into `links.json` on 2026-12-06. Review the items below once; after that, `links.json` is the source of truth.

## Dead links (repo deleted or private) (3)

- Open access books in AI, computing, applied math and related areas  https://github.com/AI-Universeity/Books
- OSGym: Super-Scalable Distributed Data Engine for Generalizable Agents  https://github.com/agiopen-org/osgym
- Open Gauss  https://github.com/math-inc/OpenGauss

## Duplicates merged (another page) (20)

- OpenMAIC - Open Multi-Agent Interactive Classroom  [Agents]
- Tongyi Deep Research  [Agents]
- Introduction to reinforcement learning and control theory  [Engineering-&-Dynamics]
- Walrus: A Cross-domain Foundation Model for Continuum Dynamics  [Fluid]
- Temporal Embeddings of Surface Spectra for Earth Representation and Analysis  [Geo-AI]
- NexaSDK - Run any AI model on any backend  [Inference]
- Interpret and manipulate the internals of deep learning models  [Interpretability]
- MIRAGE: The Illusion of Visual Understanding  [Multimodal]
- Toolkit to help you get started with Spec-Driven Development  [Non‐AI]
- Understanding Optimization in Deep Learning with Central Flows  [Optimization]
- Learning Hamiltonian Dynamics at Scale: A Differential-Geometric Approach  [Physics]
- Free Motion Capture for Everyone  [Projects]
- Prompt optimization can enable AI control research  [Prompt-Opt]
- Quantization from the ground up  [Quantization]
- An interface library for RL post training with environments  [Reinforcement-Learning]
- MPC in JAX  [Robotics]
- LabClaw – Skill Operating Layer for Stanford LabOS & Next-Gen AI Co-Scientists  [Scientific]
- Cursor for Minecraft  [Tabular]
- Learning to Reason for Hallucination Span Detection  [Thrustworty-(--Hallucination‐free)]
- Stirling-PDF is a robust, locally hosted web-based PDF manipulation tool using Docker  [Tools]

## Duplicates merged (same page) (15)

- Hierarchical agent loops with recursive self-organization  [Agents]
- Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models  [Agents]
- Hallucination Benchmark Leaderboard  [Benchmark-&-Evaluation]
- NeMo Evaluator SDK  [Benchmark-&-Evaluation]
- Executable Counterfactuals: Improving LLMs' Causal Reasoning Through Code  [Causality]
- Contrastive Language Models  [LLMs]
- https://blog.google/technology/developers/functiongemma/  [LLMs]
- Aristotle: IMO-level Automated Theorem Proving  [Math]
- Prompt optimization can enable AI control research  [Prompt-Opt]
- PageIndex: Document Index for Vectorless, Reasoning-based RAG  [RAG]
- FlashSAC: Fast and Stable Off-Policy Reinforcement Learning for High-Dimensional Robot Control  [Reinforcement-Learning]
- Learning Smooth Time-Varying Linear Policies with an Action Jacobian Penalty  [Reinforcement-Learning]
- How AI agents will change research: a scientist’s guide  [Scientific]
- The fastest and the most accurate file search toolkit for AI agents  [Search]
- Truly independent web browser  [_Footer]

## Moved to a better topic (5)

- Toolkit to help you get started with Spec-Driven Development: removed from Non-AI (spec-driven development for coding agents)
- TabTune - A Unified Library for Inference and Fine-Tuning Tabular Foundation Models: removed from Games (wrong URL on the Games page)
- Modalities, a PyTorch-native framework for distributed and reproducible foundation model training -> ['Model Training'] (training framework, was filed under Inference)
- Quantifying artificial intelligence through algorithmic generalization -> ['Generalization'] (was Uncategorized)
- AI For Good Lab’s Open Source Database -> ['Data'] (was Uncategorized)

## Titles corrected (4)

- build123d: Python parametric CAD (BREP) framework  (was: Parallel and High Performance Computing)
- TabTune - A Unified Library for Inference and Fine-Tuning Tabular Foundation Models  (was: Cursor for Minecraft (the Games entry of that name points to the TabTune URL; its real link is missing))
- LiteRT: Google's on-device runtime for high-performance ML & GenAI on edge platforms  (was: LiteLM Google's on-device runtime ...)
- Data-Driven Physical Simulations (DDPS) seminars  (was: Data-Driven Physical Simulations) seminars)

## Titles derived from the URL (please replace) (23)

- Moritz frenzel 75a11289 genaide phd generativeai activity 7383655669326966784 qW3U (linkedin.com)  https://www.linkedin.com/posts/moritz-frenzel-75a11289_genaide-phd-generativeai-activity-7383655669326966784-qW3U
- 115306424727150237 (mathstodon.xyz)  https://mathstodon.xyz/@tao/115306424727150237
- Steinbeck in cathy sine yeni bir bakis 2545442 (cumhuriyet.com.tr)  https://www.cumhuriyet.com.tr/cumhuriyet-pazar/steinbeck-in-cathy-sine-yeni-bir-bakis-2545442
- Bakteri dolu nehri tarima kazandirmanin yolunu buldular (sozcu.com.tr)  https://www.sozcu.com.tr/bakteri-dolu-nehri-tarima-kazandirmanin-yolunu-buldular-p347117
- 160 bin evin bataryasini birlestirip dev santral kuracaklar (sozcu.com.tr)  https://www.sozcu.com.tr/160-bin-evin-bataryasini-birlestirip-dev-santral-kuracaklar-p347114
- Klimayi cope attiracak icat sadece tuz yetiyor (sozcu.com.tr)  https://www.sozcu.com.tr/klimayi-cope-attiracak-icat-sadece-tuz-yetiyor-p350073
- Susuz yaylada basladi 10 bin agaca ulasti 17 yasindaki ogrencinin projesine dunya capinda odul galeri 836526 (dunya.com)  https://www.dunya.com/foto-galeri/ekonomi/susuz-yaylada-basladi-10-bin-agaca-ulasti-17-yasindaki-ogrencinin-projesine-dunya-capinda-odul-galeri-836526?p=2
- Ne lityum ne kobalt 60 bin kez sarj edilebilen pil gelistirildi galeri 836650 (dunya.com)  https://www.dunya.com/foto-galeri/ekonomi/ne-lityum-ne-kobalt-60-bin-kez-sarj-edilebilen-pil-gelistirildi-galeri-836650
- Tarlalara 25 bin koli yumurta kabugu serpmeye basladilar (sozcu.com.tr)  https://www.sozcu.com.tr/tarlalara-25-bin-koli-yumurta-kabugu-serpmeye-basladilar-p357582
- Portakaldan 60 kat fazla c vitamini bulunuyor bahcesine eken zengin oluyor (sozcu.com.tr)  https://www.sozcu.com.tr/portakaldan-60-kat-fazla-c-vitamini-bulunuyor-bahcesine-eken-zengin-oluyor-p358834
- D41586 026 02046 x (nature.com)  https://www.nature.com/articles/d41586-026-02046-x
- 20230922 how medellin is beating the heat with green corridors (bbc.com)  https://www.bbc.com/future/article/20230922-how-medellin-is-beating-the-heat-with-green-corridors
- Otoyolu baska bir renge boyadilar sicaklik 10 derece birden cakildi (sozcu.com.tr)  https://www.sozcu.com.tr/otoyolu-baska-bir-renge-boyadilar-sicaklik-10-derece-birden-cakildi-p340694
- Denize biraktiklari 70 milyon tohum imkansizi basardi (sozcu.com.tr)  https://www.sozcu.com.tr/denize-biraktiklari-70-milyon-tohum-imkansizi-basardi-p343005
- Kaldirim taslari tarihe karisiyor betonun yerine gelistirildi (sozcu.com.tr)  https://www.sozcu.com.tr/kaldirim-taslari-tarihe-karisiyor-betonun-yerine-gelistirildi-p342131
- En (groasis.com)  https://www.groasis.com/en
- Our projects (darsihmad.org)  https://darsihmad.org/our-projects/
- GitHub: ruvnet  https://github.com/ruvnet?tab=repositories
- GitHub: tw93  https://github.com/tw93
- GitHub: thu-ml  https://github.com/thu-ml
- GitHub: hazyresearch  https://github.com/hazyresearch
- GitHub: HKUDS  https://github.com/HKUDS
- GitHub: mit-han-lab  https://github.com/mit-han-lab
