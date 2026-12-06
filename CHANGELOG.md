# Changelog

## Unreleased

- Count water in golden retrievers when Comedy units are picked: how many would drink that much in a day,
  at 1.92 liters each, instead of how long one dog takes to drink it.
- Move the everyday units (light-bulb time, car distance, drops to buckets, brain power, cow gas and golden
  retrievers) from the page's script into `web/figures.js`, and test each of them in Node.
- Add `uv run update-report`, which says what changed since the page was last built: models EcoLogits added,
  removed or changed, figures that moved, whether a newer EcoLogits is out and which sources failed their check.
- Record what the page was built from in `data/ecologits_snapshot.json`, which CI checks.
- Add a weekly workflow that opens a pull request with the rebuilt page and the report when a newer EcoLogits
  is out, and fails when a source of the page no longer says what the page says.
- Count a cow's methane over 100 years at 25.3 times CO2, the IPCC's figure as corrected in October 2025,
  in place of 28. One gram of CO2e is now about 12 seconds of one cow, not 11.
- Estimate the chatbot conversation as three requests added up, one for each answer, in place of one request
  of 400 tokens.
- Make the video 8 seconds long in place of 10. That is the video the study behind EcoLogits' method compares
  models on, and a length Veo is sold in. Kling 1.6 and 2.6 leave the table. Kling 3, Sora 2 Pro, Veo 3 Fast,
  Veo 3.1 and Veo 3.1 Fast join it.
- Start the electricity setting on the world average and call it "Assumed electricity grid". The page no longer
  reads the reader's time zone to pick a country.
- Say "0 extra tokens assumed" in place of "None" for hidden thinking, put "Experimental estimates using text
  models" above the image bars, and add the assumptions behind each to the caveats.
- Teach the source checker to read a PDF, so the IPCC's errata is checked each week like the other sources.
- Give a source 90 seconds to start answering in place of 30, so a slow day at one site doesn't fail the
  weekly check. A site that can't be reached still fails after 30 seconds.
- Show the page in use at the top of the README, link to the live page, and set out what keeps the page up
  to date by itself (the weekly check, Dependabot and CI) and what still needs a person.

## 0.1.0

- Build a single-file interactive page of EcoLogits 0.12.0 estimates for text, image and video models, by task,
  number of times and country, with every step of each sum and a link to where each figure can be checked.
- Estimate models EcoLogits has no figures for from models it does have, with the reason and its sources.
- Check the page's arithmetic against EcoLogits for every model in every country when the page is built.
- Add a source checker that reads every linked page again and stops when one no longer says what the page says.
- Add pre-commit hooks, CI, unit tests in Python and Node, security scans, dependency auditing, an SBOM and
  complexity checks.
