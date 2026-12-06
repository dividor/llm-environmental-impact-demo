// Every figure on this page comes from EcoLogits, run when the page was built.
// EcoLogits' estimate grows in a straight line with the number of output tokens,
// so the build stored, for each model, each step of the estimate at zero tokens
// and its increase per token. Energy is the same wherever the model runs.
// Greenhouse gas and water are that energy times the country's figure for each
// kWh of electricity, plus a part that is the same everywhere. The build checked
// that sum against EcoLogits' own estimate for every model in every country.
// A video has no tokens. EcoLogits estimates it from its size and length, so each
// step of a video model's estimate is one figure, stored as a line that stays flat.
// EcoLogits has no estimate for images. It lists a few image models and estimates them
// like text models, so each one carries the output tokens its maker counts for one image.
(() => {
  'use strict';
  const DATA = __DEMO_DATA__;
  // The page's arithmetic and the way it writes numbers are in figures.js, which the build puts above this script.
  const {DEFAULT_ZONE, figure, whole, span, compared, listed, niceStep, step, estimate, split} = demoFigures(DATA.zones);
  const WORLD = 'WOR';
  // The page works in Wh, grams and mL. EcoLogits gives kWh, kg and liters.
  const MEASURES = {
    energy: {
      name: 'Energy', picture: 'bolt',
      units: [[1e6, 'MWh'], [1e3, 'kWh'], [1, 'Wh']],
      // Each part's name, the entry of DATA.links.parts where EcoLogits explains it, and its picture.
      parts: [['The GPUs', 'gpus', 'chip'], ['The rest of the servers', 'servers', 'server'], ['Cooling and power losses', 'overhead', 'snow']],
    },
    gwp: {
      name: 'Greenhouse gas', picture: 'cloud',
      units: [[1e6, 'tonnes CO₂e'], [1e3, 'kg CO₂e'], [1, 'g CO₂e']],
      parts: [['Making the electricity', 'electricity', 'bolt'], ['Making the hardware', 'hardware', 'factory']],
    },
    water: {
      name: 'Water', picture: 'drop',
      units: [[1e3, 'liters'], [1, 'mL']],
      parts: [['Cooling the data center', 'cooling', 'snow'], ['Power stations', 'power_stations', 'tower']],
    },
  };
  const MEASURE_KEYS = Object.keys(MEASURES);
  // A video's energy has two parts: EcoLogits gives one figure for the server and its AI chips together.
  const VIDEO_ENERGY_PARTS = [['The server and its AI chips', 'servers', 'chip'], ['Cooling and power losses', 'overhead', 'snow']];
  // The tag after a model's name, in two parts: the word a phone shows, and the rest.
  const KIND_TAGS = {known: ['', ''], open: ['Open', ' model'], estimated: ['', '']};
  // Said for a model that EcoLogits doesn't list. The table marks it with ≈.
  const INFERRED = 'Not in EcoLogits. This page estimates it from models that are.';
  // The page's pictures, each the lines of a 24 by 24 drawing. The first six are the tasks' buttons.
  const ICONS = {
    average: ['M5 4h14a1 1 0 0 1 1 1v10a1 1 0 0 1-1 1h-7l-4.5 4v-4H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z'],
    email: ['M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z', 'm3.5 6.5 8.5 7 8.5-7'],
    chat: [
      'M3.5 4h10a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H8l-3 3v-3H3.5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z',
      'M17.5 9h3a1 1 0 0 1 1 1v6a1 1 0 0 1-1 1H19v3l-3-3h-4.5a1 1 0 0 1-1-1v-1.5',
    ],
    report: ['M6 3h8l5 5v12a1 1 0 0 1-1 1H6a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1z', 'M14 3v5h5', 'M8.5 13h7', 'M8.5 17h7'],
    image: [
      'M5 4h14a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1z',
      'M10.5 9a1.5 1.5 0 1 1-3 0 1.5 1.5 0 0 1 3 0z',
      'm4.5 17 4.5-4.5 3 3 3-3 4.5 4.5',
    ],
    video: ['M4 5h16a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V6a1 1 0 0 1 1-1z', 'm10 9 5 3-5 3z'],
    // The three ways to write the figures: a flask, a globe and a smiling face.
    scientific: ['M9 3h6', 'M10 3v6l-5 9.3a1.5 1.5 0 0 0 1.3 2.2h11.4a1.5 1.5 0 0 0 1.3-2.2L14 9V3', 'M7.6 15h8.8'],
    real: [
      'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z',
      'M3 12h18',
      'M12 3c2.5 2.5 3.8 5.5 3.8 9s-1.3 6.5-3.8 9c-2.5-2.5-3.8-5.5-3.8-9S9.5 5.5 12 3z',
    ],
    comedy: ['M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18z', 'M8.5 14c.9 1.4 2.1 2.1 3.5 2.1s2.6-.7 3.5-2.1', 'M9 9.5h.01M15 9.5h.01'],
    // The rows of a model's pop-up.
    bolt: ['M13 3 5 13.5h6L10 21l9-11h-6.5z'],
    cloud: ['M7 18h10a4 4 0 0 0 .5-7.97A6 6 0 0 0 6 11.1 3.5 3.5 0 0 0 7 18z'],
    drop: ['M12 3.5c3.2 4 5.5 6.9 5.5 10a5.5 5.5 0 0 1-11 0c0-3.1 2.3-6 5.5-10z'],
    chip: ['M7 7h10v10H7z', 'M10 10h4v4h-4z', 'M10 4v3M14 4v3M10 17v3M14 17v3M4 10h3M4 14h3M17 10h3M17 14h3'],
    server: ['M4 5h16v6H4z', 'M4 13h16v6H4z', 'M7.5 8h.01M7.5 16h.01'],
    snow: ['M12 3v18', 'M4.2 7.5l15.6 9', 'M19.8 7.5l-15.6 9', 'M9.5 4.5 12 7l2.5-2.5M9.5 19.5 12 17l2.5 2.5'],
    factory: ['M4 20V10l5 3v-3l5 3V6h5v14z', 'M8 16.5h.01M12 16.5h.01M16 16.5h.01'],
    tower: ['M8 20c1.5-4 1.5-8 0-12h8c-1.5 4-1.5 8 0 12z', 'M6 20h12', 'M10 5c0-1 1-1 1-2M14 5c0-1 1-1 1-2'],
    sum: ['M17 5H7l5.5 7L7 19h10'],
    book: ['M5 4h11a2 2 0 0 1 2 2v14H7a2 2 0 0 1-2-2z', 'M5 18a2 2 0 0 1 2-2h11'],
    cube: ['M12 3l8 4.5v9L12 21l-8-4.5v-9z', 'M4 7.5l8 4.5 8-4.5', 'M12 12v9'],
    building: ['M5 20V5h9v15', 'M14 10h5v10', 'M3 20h18', 'M8 8.5h3M8 12h3M8 15.5h3'],
    code: ['M9 7l-5 5 5 5', 'M15 7l5 5-5 5'],
    tag: ['M4 4h8l8 8-8 8-8-8z', 'M8.5 8.5h.01'],
  };
  const ZONE_NAMES = Object.fromEntries(DATA.regions.map(region => [region.code, region.label]));
  // Everyday comparisons: [use below this amount, size of one, plural, singular].
  const TIME_STEPS = [[90, 1, 'seconds', 'second'], [5400, 60, 'minutes', 'minute'], [172800, 3600, 'hours', 'hour'],
    [63072000, 86400, 'days', 'day'], [Infinity, 31536000, 'years', 'year']];
  const ROAD_STEPS = [[1, 0.01, 'centimeters', 'centimeter'], [1000, 1, 'meters', 'meter'], [Infinity, 1000, 'kilometers', 'kilometer']];
  const WATER_STEPS = [[10, 0.05, 'drops', 'drop'], [500, 5, 'teaspoons', 'teaspoon'], [25000, 250, 'glasses', 'glass'],
    [Infinity, 10000, 'buckets', 'bucket']];
  // The US EPA's average gasoline car emits about 400 grams of CO2 a mile.
  const GRAMS_PER_METER = 400 / 1609.344;
  // One cow belches about 220 pounds of methane a year, and methane warms the air 28 times as much as
  // CO2 (UC Davis, 2019). Another 1 to 3 percent of a cow's methane leaves from its other end (Dressler
  // et al., Translational Animal Science, 2024), counted here as 2 percent. In all a cow gives off
  // about 224 pounds a year, 2,851 kg of CO2e, so one gram takes a cow about 11 seconds.
  const COW_OTHER_END_SHARE = 0.02;
  const COW_SECONDS_PER_GRAM = 365 * 86400 / (220 / (1 - COW_OTHER_END_SHARE) * 453.59237 * 28);
  // An adult dog needs about one ounce of water a day for each pound it weighs, and a golden retriever
  // weighs 55 to 75 pounds (American Kennel Club). A 65-pound dog needs 65 US fluid ounces a day,
  // 1.92 liters. So water is counted in golden retrievers: how many would drink that much in a day.
  const DOGS_PER_ML = 1 / (65 * 29.5735295625);
  const DOG_STEPS = [[Infinity, 1, 'golden retrievers', 'golden retriever']];
  // The banner above the table while Scientific is picked: a picture, how the picture moves, a heading
  // and what the unit is. The stylesheet holds one motion for each name.
  const SCIENTIFIC = {
    energy: {
      emoji: '⚡', motion: 'flicker',
      title: 'Measured in watt-hours.',
      note: () => ['A watt-hour (Wh) is what a 1-watt device uses in an hour. Electricity bills count kilowatt-hours (kWh), 1,000 Wh each.'],
    },
    gwp: {
      emoji: '🌡️', motion: 'rise',
      title: 'Measured in CO₂ equivalent.',
      note: () => ['CO₂ equivalent (CO₂e), in grams, counts every greenhouse gas as the CO₂ that would warm the air as much.'],
    },
    water: {
      emoji: '🧪', motion: 'swirl',
      title: 'Measured in milliliters.',
      note: () => ['A milliliter (mL) is a thousandth of a liter. A teaspoon holds about 5 mL.'],
    },
  };
  // Other ways to write a figure than in Wh, grams and mL. For each measure: what one Wh, gram or mL
  // comes to, the units to count that in, the banner above the table (a picture, how the picture moves,
  // a heading and what the figures are, with the source of the comparison), and the sentence in a
  // model's pop-up. A banner with a shout swaps its picture for that word for a moment.
  // A banner's heading fits one line on a phone and its sentences fit three, so the banner stays small.
  const UNITS = {
    real: {
      // A 100-watt bulb runs for 36 seconds on 1 Wh.
      energy: {
        per: 36, steps: TIME_STEPS, emoji: '💡', motion: 'glow',
        title: 'Measured in light-bulb time.',
        note: () => ['Each figure is how long a 100-watt light bulb would stay lit on the same energy.'],
        said: text => `Lights a 100-watt light bulb for ${text}`,
      },
      gwp: {
        per: 1 / GRAMS_PER_METER, steps: ROAD_STEPS, emoji: '🚗', motion: 'drive',
        title: 'Measured in car distance.',
        note: () => [
          'An average gasoline car emits about 400 grams of CO₂ a mile (', sourceOf('car'),
          '). Each figure is how far it drives to emit the same.',
        ],
        said: text => `A gasoline car driving ${text}`,
      },
      water: {
        per: 1, steps: WATER_STEPS, emoji: '💧', motion: 'drip',
        title: 'Measured in drops to buckets.',
        note: () => ['A drop is 0.05 mL, a teaspoon 5 mL, a glass 250 mL and a bucket 10 liters.'],
        said: text => `${text} of water`,
      },
    },
    comedy: {
      // A human brain runs on about 20 watts (Balasubramanian, PNAS, 2021): 180 seconds on 1 Wh.
      energy: {
        per: 180, steps: TIME_STEPS, emoji: '🧠', motion: 'throb',
        title: 'Measured in brain power.',
        note: () => [
          'A human brain runs on about 20 watts (', sourceOf('brain', 'PNAS, 2021'),
          '). Each figure is how long one brain could run on the same energy.',
        ],
        said: text => `Runs a human brain for ${text}`,
      },
      gwp: {
        per: COW_SECONDS_PER_GRAM, steps: TIME_STEPS, emoji: '🐄', motion: 'puff',
        title: 'Measured in cow gas.',
        note: () => [
          'Each figure is how long one cow takes to burp and pass that amount of greenhouse gases (',
          sourceOf('cow'), '; ', sourceOf('cow_other_end'), ').',
        ],
        said: text => `One cow gives off that amount of greenhouse gases in ${text}`,
      },
      water: {
        per: DOGS_PER_ML, steps: DOG_STEPS, emoji: '🐕', motion: 'woof', shout: 'Woof!',
        title: 'Thirsty golden retrievers.',
        note: () => [
          'Each figure is how many golden retrievers would drink that much in a day, at 1.9 liters each (',
          sourceOf('dog'), ').',
        ],
        said: text => `A day's drinking water for ${text}`,
      },
    },
  };

  const $ = id => document.getElementById(id);
  const state = {
    request: DATA.requests[0],
    zone: homeCountry(),
    thinking: 0,
    times: 10,
    metric: 'energy',
    units: 'scientific',
  };
  // The league table's rows: one set each for the models that write text, make images and make video.
  const tables = {text: [], image: [], video: []};
  const detail = {};
  // Shown in the hidden-thinking list while the image or the video is picked.
  const noThinking = new Option('', '');
  // The task whose tab is open in the pop-up.
  let shown = state.request;

  function make(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  // ---- Numbers as text
  function unitFor(measure, value) {
    const units = MEASURES[measure].units;
    return units.find(([size]) => value >= size) || units[units.length - 1];
  }
  // The unit the league table is written in: [how many Wh, grams or mL make one, its name, its name for one].
  function tableUnit(measure, value) {
    const other = UNITS[state.units];
    if (!other) {
      const [size, unit] = unitFor(measure, value);
      return [size, unit, unit];
    }
    const {per, steps} = other[measure];
    const [, size, plural, singular] = steps.find(([limit]) => value * per < limit);
    return [size / per, plural, singular];
  }
  function amount(measure, low, high) {
    const [size, unit] = unitFor(measure, high);
    return `${span(low / size, high / size)} ${unit}`;
  }
  // A link inside a pop-up opens in a new tab, so the pop-up stays as the reader left it.
  function inNewTab(link) {
    link.target = '_blank';
    link.rel = 'noopener';
    link.append(make('span', 'visually-hidden', ' (opens in a new tab)'));
    return link;
  }
  // A link to a source.
  function sourceLink(text, href) {
    if (!href) throw new Error(`The page has no link for "${text}"`);
    const link = make('a', '', text);
    link.href = href;
    return inNewTab(link);
  }
  // The page where the figure behind an everyday comparison comes from.
  // A link to the source of a comparison, under the source's own name or a shorter one.
  function sourceOf(key, label) {
    const source = DATA.links.comparisons[key];
    if (!source) throw new Error(`The page has no source for the comparison "${key}"`);
    return sourceLink(label || source.label, source.url);
  }
  function icon(id) {
    if (!ICONS[id]) throw new Error(`The page has no picture called "${id}"`);
    const space = 'http://www.w3.org/2000/svg';
    const drawing = document.createElementNS(space, 'svg');
    drawing.setAttribute('class', 'icon');
    drawing.setAttribute('viewBox', '0 0 24 24');
    drawing.setAttribute('aria-hidden', 'true');
    drawing.setAttribute('focusable', 'false');
    ICONS[id].forEach(line => {
      const path = document.createElementNS(space, 'path');
      path.setAttribute('d', line);
      drawing.append(path);
    });
    return drawing;
  }
  function openDialog(id) {
    $(id).showModal();
    $(id).querySelector('.detail-body').scrollTop = 0;
  }
  // Links in a row, as "a, b and c".
  function listedNodes(nodes) {
    return nodes.flatMap((node, n) => {
      if (n === 0) return [node];
      return [n === nodes.length - 1 ? ' and ' : ', ', node];
    });
  }
  // The comparison under each total in a model's pop-up. It is the comedy one while Comedy is picked.
  function equivalent(measure, low, high) {
    const {per, steps, said} = (UNITS[state.units] || UNITS.real)[measure];
    return said(compared(low * per, high * per, steps));
  }

  // ---- Reading EcoLogits' figures
  // What a task asks for: 'text', 'image' or 'video'.
  function kindOf(request = state.request) {
    return request.kind || 'text';
  }
  function isVideo(request = state.request) {
    return kindOf(request) === 'video';
  }
  // The output tokens a model's estimate is for. An image model's are the tokens its maker counts
  // for one image. A video has no tokens. Hidden thinking applies to neither.
  function tokensFor(model) {
    if (model.image_tokens) return model.image_tokens;
    return isVideo() ? 0 : state.request.output_tokens + state.thinking;
  }
  function sizeText(request) {
    return `${request.width} by ${request.height} pixels`;
  }
  function videoText(request) {
    return `${request.seconds}-second video, ${sizeText(request)}`;
  }
  // The reader's own country, from the time zone their device is set to. Nothing is sent anywhere.
  // A device set to a zone that belongs to no country, such as UTC, starts on the world average.
  function homeCountry() {
    const timeZone = Intl.DateTimeFormat().resolvedOptions().timeZone;
    const found = Object.entries(DATA.time_zones).find(([, zones]) => zones.includes(timeZone));
    return found ? found[0] : WORLD;
  }
  function homeZone(model) {
    const zones = new Set(model.stand_ins.map(standIn => standIn.default_zone));
    return zones.size === 1 ? [...zones][0] : null;
  }
  function zoneName(code) {
    return ZONE_NAMES[code];
  }
  // ---- Range bars: each runs from the lowest estimate to the highest
  function place(range, low, high, max) {
    range.style.left = `min(${low / max * 100}%, calc(100% - 4px))`;
    range.style.width = `${(high - low) / max * 100}%`;
  }
  function rangeTrack() {
    const track = make('span', 'track');
    const range = make('i', 'range');
    track.append(range);
    return {track, range};
  }
  // The numbers along the top of the chart, one every `gap`. The last one carries the unit, if it is given one.
  function tickLabels(top, gap, unit) {
    const labels = [];
    for (let n = 0; n * gap <= top * 1.0001; n += 1) {
      const at = n * gap / top;
      const label = make('span', at > 0.9 ? 'end' : '', figure(n * gap));
      label.style.left = `${at * 100}%`;
      labels.push(label);
    }
    if (unit) labels[labels.length - 1].textContent += ` ${unit}`;
    return labels;
  }
  // Whether two of the numbers run into each other, or one runs off the right-hand end.
  function crowded(labels) {
    const boxes = labels.map(label => label.getBoundingClientRect());
    const edge = $('ticks').getBoundingClientRect().right;
    return boxes.some((box, n) => box.right > edge + 1 || (n > 0 && box.left < boxes[n - 1].right + 6));
  }
  // Paints the numbers along the top of the chart, up to `top` in the table's unit.
  function paintAxis(top, unit) {
    // Fewer numbers when they would run into each other, as a long unit's do on a phone.
    const fits = [4, 3, 2].some(count => {
      const labels = tickLabels(top, niceStep(top / count), unit);
      $('ticks').replaceChildren(...labels);
      // A last number that would run off the right-hand end stops at its tick instead of sitting over it.
      const last = labels[labels.length - 1];
      if (last.getBoundingClientRect().right > $('ticks').getBoundingClientRect().right + 1) last.className = 'end';
      return !crowded(labels);
    });
    if (fits) return;
    // Too narrow even for two numbers: only the last one stays, because it carries the unit.
    const last = $('ticks').lastElementChild;
    last.className = 'end';
    $('ticks').replaceChildren(last);
  }
  // How wide a node's text is when it is written on one line.
  function textWidth(node) {
    const range = document.createRange();
    range.selectNodeContents(node);
    return range.getBoundingClientRect().width;
  }

  // ---- The league table: one row for each model, highest estimate first
  function buildRow(model) {
    const row = make('button', 'row');
    row.type = 'button';
    const rank = make('span', 'rank');
    const name = make('span', 'row-name');
    name.append(make('span', 'row-label', model.label));
    if (model.kind === 'estimated') {
      const mark = make('span', 'inferred', '≈');
      mark.setAttribute('aria-hidden', 'true');
      mark.title = INFERRED;
      name.append(mark, make('span', 'visually-hidden', `. ${INFERRED}`));
    }
    const [short, more] = model.image_quality ? [capital(model.image_quality), ' quality'] : KIND_TAGS[model.kind];
    const tag = make('small', model.image_quality ? 'row-tag setting' : 'row-tag', short);
    // On a phone a tag is its first word alone, "Medium" or "Open", so that it stays on the name's line.
    if (more) tag.append(make('span', 'tag-more', more));
    name.append(tag);
    const {track, range} = rangeTrack();
    const value = make('span', 'row-value');
    const info = make('span', 'info', 'i');
    info.setAttribute('aria-hidden', 'true');
    row.append(rank, name, track, value, info, make('span', 'visually-hidden', '. Show how this is worked out'));
    row.addEventListener('click', () => openDetail(model, state.zone));
    return {model, row, rank, range, value};
  }
  // A row with no bar: an image model whose maker gives no token count, so there is nothing to estimate.
  function buildBare(model) {
    const row = make('button', 'row bare');
    row.type = 'button';
    // It has no place in the ranking, so the place for a rank stays empty and keeps the names in line.
    const rank = make('span', 'rank');
    const name = make('span', 'row-name');
    name.append(make('span', 'row-label', model.label));
    const track = make('span', 'track none');
    // A narrow screen hides these two, so the words a screen reader hears are written out after them.
    const value = make('span', 'row-value', 'No estimate');
    const info = make('span', 'info', 'i');
    [rank, track, value, info].forEach(part => part.setAttribute('aria-hidden', 'true'));
    row.append(rank, name, track, value, info, make('span', 'visually-hidden', '. No estimate. Show why'));
    row.addEventListener('click', () => openBare(model));
    return row;
  }
  // The rows with no bar, under their makers' names, in the order the page's data lists them.
  function buildBareGroups() {
    const makers = [...new Set(DATA.unestimated_images.map(model => model.maker))];
    return makers.map((maker, at) => {
      const group = make('div', 'maker-group');
      const heading = make('p', 'maker', maker);
      heading.id = `maker-${at}`;
      group.setAttribute('role', 'group');
      group.setAttribute('aria-labelledby', heading.id);
      group.append(heading, ...DATA.unestimated_images.filter(model => model.maker === maker).map(buildBare));
      return group;
    });
  }
  // One banner for each way of writing each measure: a picture that moves, a heading and what the figures are.
  // All nine sit in the same place, so the box is always as tall as the tallest of them.
  function buildBanners() {
    const sets = {scientific: SCIENTIFIC, ...UNITS};
    $('unit-note').append(...Object.entries(sets).flatMap(([units, measures]) => MEASURE_KEYS.map(measure => {
      const {emoji, motion, shout, title, note} = measures[measure];
      if (!motion) throw new Error(`The banner "${units}/${measure}" does not say how its picture moves`);
      const banner = make('div', 'unit-banner');
      banner.dataset.key = `${units}/${measure}`;
      // The picture sits in a box of its own, so the stylesheet can hide it while a shout takes its place.
      const picture = make('span', `unit-emoji moves-${motion}`);
      picture.append(make('span', 'unit-face', emoji));
      if (shout) picture.dataset.shout = shout;
      picture.setAttribute('aria-hidden', 'true');
      const words = make('p', 'unit-text');
      words.append(...note());
      banner.append(picture, make('strong', 'unit-title', title), words);
      return banner;
    })));
  }
  function buildChart() {
    buildBanners();
    tables.text.push(...DATA.models.map(buildRow));
    tables.image.push(...DATA.image_models.map(buildRow));
    tables.video.push(...DATA.video_models.map(buildRow));
    $('unestimated-rows').append(...buildBareGroups());
  }
  function paintChart() {
    const {metric, times, zone} = state;
    const rows = tables[kindOf()].map(each => ({
      ...each,
      now: estimate(each.model, zone, metric, tokensFor(each.model)),
    }));
    // The right-hand end of the bars: the highest estimate in the table for the task picked.
    const max = Math.max(...rows.map(row => row.now.high));
    const [size, unit, one] = tableUnit(metric, max * times);
    $('video-note').hidden = !isVideo();
    $('unestimated').hidden = kindOf() !== 'image';
    $('inferred-key').hidden = !rows.some(each => each.model.kind === 'estimated');
    // The banner that says what the figures are measured in. The others stay in place, unseen.
    $('unit-note').querySelectorAll('.unit-banner').forEach(banner => {
      const shown = banner.dataset.key === `${state.units}/${metric}`;
      banner.classList.toggle('shown', shown);
      // Comments left on the page are pinned to these three names, so the banner in use carries them.
      for (const part of ['unit-emoji', 'unit-title', 'unit-text']) {
        const piece = banner.querySelector(`.${part}`);
        if (shown) piece.id = part;
        else piece.removeAttribute('id');
      }
    });
    rows.sort((a, b) => b.now.high - a.now.high);
    rows.forEach((each, at) => {
      each.rank.textContent = String(at + 1);
      place(each.range, each.now.low, each.now.high, max);
      const text = span(each.now.low * times / size, each.now.high * times / size, 2, '–');
      // On a narrow screen the unit is written once, over the figures' column, and only read out here.
      each.value.replaceChildren(make('span', 'figures', text), make('span', 'row-unit', ` ${text === '1' ? one : unit}`));
    });
    const box = $('model-rows');
    if (box.children.length !== rows.length || rows.some((each, at) => box.children[at] !== each.row)) {
      box.replaceChildren(...rows.map(each => each.row));
    }
    // The figures' column is as wide as the longest figure, so every bar starts and ends at the same place.
    // A narrow screen's rows leave the unit out, so there the column is as wide as the longest run of digits.
    // There the unit heads that column instead: a word with a capital, a symbol such as kWh as it is written.
    const unitShown = getComputedStyle(rows[0].value.lastElementChild).position !== 'absolute';
    const head = $('axis-unit');
    head.textContent = /^(k?Wh|k?g CO₂e|mL)$/.test(unit) ? unit : capital(unit);
    const widest = Math.max(
      ...rows.map(each => textWidth(unitShown ? each.value : each.value.firstElementChild)),
      unitShown ? 0 : textWidth(head),
    );
    box.parentElement.style.setProperty('--value', `${Math.ceil(widest) + 1}px`);
    paintAxis(max * times / size, unitShown ? unit : '');
  }

  // ---- How one figure is worked out: opened by a row's i
  function buildDetail() {
    MEASURE_KEYS.forEach(key => {
      const section = make('section', 'measure');
      const top = make('div', 'measure-top');
      const total = make('p', 'total');
      const title = make('h3');
      title.append(icon(MEASURES[key].picture), MEASURES[key].name);
      top.append(title, total);
      const equiv = make('p', 'equiv');
      const table = make('table', 'parts');
      const headRow = make('tr');
      const heads = [make('th'), make('th'), make('th')];
      heads.forEach(cell => { cell.scope = 'col'; });
      headRow.append(...heads);
      const head = make('thead');
      head.append(headRow);
      const body = make('tbody');
      table.append(head, body);
      section.append(top, equiv, table);
      $('measures').append(section);
      detail[key] = {total, equiv, heads, body};
    });
    $('sources-note').textContent = `Each link opens in a new tab and shows EcoLogits ${DATA.ecologits_version}, `
      + 'the version behind these figures.';
  }
  // The parts of one total, each with the page where EcoLogits explains that step.
  function partsOf(model, key) {
    const links = model.video ? DATA.links.video_parts : DATA.links.parts;
    const parts = model.video && key === 'energy' ? VIDEO_ENERGY_PARTS : MEASURES[key].parts;
    return parts.map(([name, link, picture]) => [name, links[link], picture]);
  }
  // One row of a breakdown: a part's picture and name, what goes into it, then its lowest and highest
  // figure. The part's name opens EcoLogits' own account of that step. The total has no link.
  function partRow(name, href, note, figures, picture) {
    const row = make('tr', href ? '' : 'sum');
    const label = make('th');
    label.scope = 'row';
    const words = make('span', 'part-words');
    words.append(href ? sourceLink(name, href) : name, make('small', '', note));
    const part = make('span', 'part');
    part.append(icon(picture), words);
    label.append(part);
    row.append(label, ...figures.map(text => make('td', '', text)));
    return row;
  }
  function metaText(model, zone) {
    const {request, thinking, times} = state;
    const home = homeZone(model);
    let where = " Model location: EcoLogits' default.";
    if (zone !== DEFAULT_ZONE) where = ` Model location: ${zoneName(zone)}.`;
    else if (home) where = ` Model location: ${zoneName(home)}, EcoLogits' default.`;
    if (model.video) {
      const sound = model.stand_ins[0].makes_sound ? 'with sound' : 'without sound';
      const videos = times > 1 ? ` These totals are for ${whole(times)} videos.` : '';
      return `The answer is a ${videoText(request)}, ${sound}.${where}${videos}`;
    }
    if (model.image_tokens) {
      const images = times > 1 ? ` These totals are for ${whole(times)} images.` : '';
      return `The answer is one image, ${sizeText(request)}${atQuality(model)}, which ${model.maker} counts as ${whole(model.image_tokens)} output tokens.${where}${images}`;
    }
    const length = `The answer is ${whole(request.output_tokens)} tokens long`;
    const thought = thinking ? `, after ${whole(thinking)} hidden thinking tokens` : '';
    const repeated = times > 1 ? ` These totals are for ${whole(times)} answers.` : '';
    return `${length}${thought}.${where}${repeated}`;
  }
  function whyParts(model) {
    const standIns = model.stand_ins;
    if (model.video) {
      return [
        'EcoLogits works out how long this model takes to make the video, then multiplies that time by the power of the server it pictures. ',
        sourceLink('How EcoLogits estimates a video', DATA.links.video_method),
      ];
    }
    // An image is counted in the output tokens its maker gives for it, then estimated like text.
    const counted = model.image_tokens ? [
      'EcoLogits has no estimate for images. This is its estimate for text, run for the output tokens of one image. ',
      sourceLink(`${model.maker} counts one image of this size${atQuality(model)} as ${whole(model.image_tokens)} output tokens`, model.image_source),
      '. ',
    ] : [];
    if (model.kind === 'estimated') {
      const names = listed(standIns.map(standIn => standIn.label));
      return [...counted, standIns.length === 1
        ? `EcoLogits doesn't list ${model.label}. These are its figures for ${names}, a model it does list.`
        : `EcoLogits doesn't list ${model.label}. The range runs from the lowest to the highest estimate for ${standIns.length} models it does list: ${names}.`];
    }
    const [standIn] = standIns;
    const size = `${span(standIn.total_b[0], standIn.total_b[1], 3)} billion parameters`;
    const sized = standIn.size_published ? [`EcoLogits knows this model's size: ${size}.`] : [
      `${model.maker} hasn't released this model's size. EcoLogits guesses ${size}. `,
      sourceLink("How EcoLogits guesses a model's size", DATA.links.sizes),
    ];
    return [...counted, ...sized];
  }
  // A word with its first letter as a capital, for text that opens a line.
  function capital(word) {
    return word.charAt(0).toUpperCase() + word.slice(1);
  }
  // The quality setting an image model's count is for, where its maker has one.
  function atQuality(model) {
    return model.image_quality ? ` at ${model.image_quality} quality` : '';
  }
  // Where the image models' token counts come from: one sentence for each source, with its lowest and highest count.
  function imageCounts() {
    const sources = new Map();
    DATA.image_models.forEach(model => {
      const found = sources.get(model.image_counted_by) || {hrefs: new Set(), counts: [], quality: false};
      found.hrefs.add(model.image_source);
      found.counts.push(model.image_tokens);
      found.quality = found.quality || Boolean(model.image_quality);
      sources.set(model.image_counted_by, found);
    });
    // The link goes to the section that gives the counts, or to the top of the page when each model has its own.
    return [...sources].flatMap(([name, {hrefs, counts, quality}]) => [
      ' By ',
      sourceLink(name, hrefs.size === 1 ? [...hrefs][0] : [...hrefs][0].split('#')[0]),
      ` that is ${whole(Math.min(...counts))} to ${whole(Math.max(...counts))} tokens, depending on the model${quality ? ' and the quality setting' : ''}.`,
    ]);
  }
  // What one request to this model makes: its share of the hardware is named after it.
  function madeBy(model) {
    if (model.video) return 'video';
    return model.image_tokens ? 'image' : 'answer';
  }
  // Where a reader can check this model's figures: EcoLogits' method, its own files and its code.
  function sourceRows(model, zone) {
    const standIns = model.stand_ins;
    const hosts = [...new Map(standIns.map(standIn => [standIn.host, standIn.settings_url]))];
    const zones = [...new Set(zone === DEFAULT_ZONE ? standIns.map(standIn => standIn.default_zone) : [zone])];
    const method = model.video
      ? sourceLink('How EcoLogits estimates a video', DATA.links.video_method)
      : sourceLink('How EcoLogits estimates energy, greenhouse gas and water', DATA.links.method);
    const rows = [
      ['Method', 'book', [method]],
      [standIns.length > 1 ? 'Models' : 'Model', 'cube', [
        ...listedNodes(standIns.map(standIn => sourceLink(standIn.label, standIn.model_url))),
        model.video ? " in EcoLogits' list of video models" : " in EcoLogits' model list",
      ]],
      ['Data centers', 'building', ["EcoLogits' settings for ", ...listedNodes(hosts.map(([host, href]) => sourceLink(host, href)))]],
      ['Electricity', 'bolt', [
        ...listedNodes(zones.map(code => sourceLink(zoneName(code), DATA.zones[code].source_url))),
        " in EcoLogits' electricity data",
      ]],
      ['Code', 'code', [sourceLink('The calculation in EcoLogits', model.video ? DATA.links.video_calculation : DATA.links.calculation)]],
    ];
    if (model.image_tokens) {
      rows.splice(1, 0, ['Tokens', 'tag', [sourceLink(model.image_basis, model.image_source), ', the source of the output tokens of one image']]);
    }
    return rows.map(([kind, picture, parts]) => {
      const item = make('li');
      const label = make('strong');
      label.append(icon(picture), kind);
      const body = make('span');
      body.append(...parts);
      item.append(label, body);
      return item;
    });
  }
  // What goes into each part, for the model behind the lowest figure and the one behind the highest.
  function partNotes(model, key, zone, ends, tokens) {
    const [low, high] = ends;
    const zones = new Set(zone === DEFAULT_ZONE ? ends.map(end => end.default_zone) : [zone]);
    const grid = zones.size === 1 ? [...zones][0] : null;
    const overhead = span((low.pue[0] - 1) * 100, (high.pue[1] - 1) * 100);
    if (key === 'energy' && model.video) {
      const seconds = step(model, 0, 'low', 'seconds', tokens);
      const power = span(low.server_kw[0], high.server_kw[1], 3);
      return [
        `A server with ${low.chips} AI chips, drawing ${power} kW for ${compared(seconds, seconds, TIME_STEPS)}`,
        `Adds ${overhead}% to the server's energy`,
      ];
    }
    if (key === 'energy') {
      const gpus = [low.steps.gpu_count[0], high.steps.gpu_count[1]];
      const seconds = [low.steps.low.seconds, high.steps.high.seconds].map(([base, perToken]) => base + perToken * tokens);
      const time = compared(Math.min(...seconds), Math.max(...seconds), TIME_STEPS);
      return [
        `${span(gpus[0], gpus[1], 3)} ${gpus[1] === 1 ? 'GPU' : 'GPUs'} for ${time}, shared with other requests`,
        '',
        `Adds ${overhead}% to the servers' energy`,
      ];
    }
    if (key === 'gwp') {
      return [
        grid ? `${figure(DATA.zones[grid].gwp_kg_per_kwh * 1000, 3)} g CO₂e for each kWh (${zoneName(grid)})` : '',
        `This ${madeBy(model)}'s share of building the ${model.video ? 'server' : 'servers'}`,
      ];
    }
    const cooling = span(low.onsite_water_l_per_kwh[0], high.onsite_water_l_per_kwh[1], 3);
    return [
      model.video ? `${cooling} liters for each kWh the server uses` : `${cooling} liters for each kWh the servers use`,
      grid ? `${figure(DATA.zones[grid].water_l_per_kwh, 3)} liters for each kWh (${zoneName(grid)})` : '',
    ];
  }
  // The pop-up's figures and its links to EcoLogits, which a model with no estimate doesn't have.
  function showEstimate(has) {
    $('measures').hidden = !has;
    $('read-source').hidden = !has;
  }
  // Why a row has no bar: how its maker prices the model, and where the maker says so.
  function openBare(model) {
    $('detail-title').textContent = model.label;
    $('detail-meta').textContent = `An image model from ${model.maker}. This page has no estimate for it.`;
    $('why').replaceChildren(
      `${model.maker} prices it ${model.priced}, and gives no count of output tokens for an image. `
      + 'EcoLogits works from that count, so there is nothing to run it on. This page does not guess one. ',
      sourceLink(model.source_label, model.source),
    );
    $('borrowed').hidden = true;
    showEstimate(false);
    openDialog('detail');
  }
  function openDetail(model, zone) {
    const {times} = state;
    const tokens = tokensFor(model);
    showEstimate(true);
    $('detail-title').textContent = model.image_quality ? `${model.label}, ${model.image_quality} quality` : model.label;
    $('detail-meta').textContent = metaText(model, zone);
    $('why').replaceChildren(...whyParts(model));
    $('source-links').replaceChildren(...sourceRows(model, zone));
    $('borrowed').hidden = model.kind !== 'estimated';
    $('borrowed').open = false;
    if (model.kind === 'estimated') {
      $('assumption').textContent = model.assumption;
      $('sources').replaceChildren(...model.citations.map(citation => {
        const item = make('li');
        const link = make('a', '', citation.label);
        link.href = citation.url;
        item.append(link);
        return item;
      }));
    }
    MEASURE_KEYS.forEach(key => {
      const refs = detail[key];
      const now = split(model, zone, key, tokens);
      const {low, high, lowAt, highAt} = now.total;
      const ends = [model.stand_ins[lowAt], model.stand_ins[highAt]];
      const [size, unit] = unitFor(key, high * times);
      refs.total.textContent = amount(key, low * times, high * times);
      refs.equiv.textContent = equivalent(key, low * times, high * times);
      refs.heads[0].textContent = `In ${unit}`;
      // A model EcoLogits doesn't list borrows others: name the one behind each end of the range.
      const borrowed = model.stand_ins.length > 1;
      refs.heads[1].textContent = borrowed ? `Lowest: as ${ends[0].label}` : 'Lowest';
      refs.heads[2].textContent = borrowed ? `Highest: as ${ends[1].label}` : 'Highest';
      const notes = partNotes(model, key, zone, ends, tokens);
      // Three figures, so the parts visibly add up to the total.
      const shown = values => values.map(value => figure(value * times / size, 3));
      refs.body.replaceChildren(
        ...partsOf(model, key).map(([name, href, picture], n) => partRow(name, href, notes[n], shown([now.low[n], now.high[n]]), picture)),
        partRow('Total', '', '', shown([low, high]), 'sum'),
      );
    });
    openDialog('detail');
  }

  // ---- The task: how many tokens it counts, where that count comes from, and an example
  // The answer's tokens are colored while the box under it is ticked, and the legend explains the colors.
  function paintTokens(request) {
    const colored = $('show-tokens').checked;
    $('chat').classList.toggle('show-tokens', colored);
    $('token-legend').hidden = kindOf(request) !== 'text' || !colored;
  }
  // An example question in bold, then its answer, one colored piece for each token.
  function turnNodes(turn) {
    const answer = make('p', 'said');
    answer.append(...turn.pieces.map((piece, n) => make('span', n % 2 ? 'tok alt' : 'tok', piece)));
    return [make('p', 'said question', turn.prompt), answer];
  }
  // Opens a task's tab in the pop-up: what the task counts, where that count comes from, and an example.
  // It doesn't change which task is picked on the page.
  function showRequest(request) {
    const kind = kindOf(request);
    [...$('task-tabs').children].forEach(tab => {
      const open = tab.id === `tab-${request.id}`;
      tab.setAttribute('aria-selected', String(open));
      tab.tabIndex = open ? 0 : -1;
    });
    $('task-panel').setAttribute('aria-labelledby', `tab-${request.id}`);
    if (kind === 'image') {
      $('question-meta').replaceChildren(
        'A sample request. EcoLogits has no estimate for images, so each image is estimated as text, from the output tokens its maker counts for one image of this size.',
        ...imageCounts(),
      );
      $('chat').replaceChildren(
        make('p', 'said question', request.prompt),
        $('sample-image').content.cloneNode(true),
        make('p', 'said', `One image, ${sizeText(request)}, shown smaller here. This one is a drawing made for this page, not a picture from an image model.`),
      );
    } else if (kind === 'video') {
      $('question-meta').replaceChildren('A sample request. EcoLogits estimates a video from its size and length, not from tokens.');
      $('chat').replaceChildren(
        make('p', 'said question', request.prompt),
        make('p', 'said', `A ${videoText(request)}, which EcoLogits counts as ${whole(request.frames)} frames. No video was made for this page.`),
      );
    } else {
      $('question-meta').replaceChildren(
        make('strong', '', `${whole(request.output_tokens)} tokens of answer. `),
        ...request.basis.map(part => (typeof part === 'string' ? part : sourceLink(part.text, part.url))),
      );
      $('chat').replaceChildren(...request.turns.flatMap(turnNodes));
    }
    $('example-note').hidden = kind !== 'text';
    $('example-note').textContent = kind === 'text' ? request.example : '';
    $('show-tokens').closest('label').hidden = kind !== 'text';
    shown = request;
    paintTokens(request);
    $('task-panel').scrollTop = 0;
  }
  // The arrow keys move from one tab to the next, as they do in any set of tabs.
  function moveTab(event) {
    const tabs = [...$('task-tabs').children];
    const at = tabs.indexOf(document.activeElement);
    const moves = {ArrowRight: at + 1, ArrowLeft: at - 1, Home: 0, End: tabs.length - 1};
    if (!(event.key in moves)) return;
    event.preventDefault();
    const to = (moves[event.key] + tabs.length) % tabs.length;
    showRequest(DATA.requests[to]);
    tabs[to].focus();
  }
  function paintRequest() {
    const {request} = state;
    $('request-tiles').querySelectorAll('.tile').forEach(button => {
      button.setAttribute('aria-pressed', String(button.dataset.key === request.id));
      // Each task's name says how many times it is done: "10 emails". Done once, it is the name alone.
      const {label, plural} = DATA.requests.find(each => each.id === button.dataset.key);
      const name = button.querySelector('.tile-name');
      const many = state.times > 1;
      // The count stays in one piece, and so does a word with a hyphen, such as "5-page".
      const words = (many ? plural : label).split(' ').flatMap(word => [' ', word.includes('-') ? make('span', 'tile-times', word) : word]);
      if (many) name.replaceChildren(make('span', 'tile-times', whole(state.times)), ...words);
      else name.replaceChildren(...words.slice(1));
    });
    // Hidden thinking doesn't apply to an image or a video, so its list says so and can't be changed.
    const kind = kindOf();
    const thinking = $('thinking-select');
    noThinking.text = kind === 'image' ? 'Not for images' : 'Not for a video';
    if (kind === 'text') noThinking.remove();
    else thinking.append(noThinking);
    thinking.value = kind === 'text' ? String(state.thinking) : '';
    thinking.disabled = kind !== 'text';
  }

  function paint() {
    paintRequest();
    paintChart();
  }

  // ---- The controls
  function buildControls() {
    $('request-tiles').append(...DATA.requests.map(request => {
      const button = make('button', 'tile');
      button.type = 'button';
      button.dataset.key = request.id;
      button.append(icon(request.id), make('span', 'tile-name', request.label));
      button.addEventListener('click', () => { state.request = request; paint(); });
      return button;
    }));
    // The i beside "Task" opens a pop-up with a tab for each task. It starts on the task that is picked.
    $('task-tabs').append(...DATA.requests.map(request => {
      const tab = make('button', 'tab', request.label);
      tab.type = 'button';
      tab.id = `tab-${request.id}`;
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-controls', 'task-panel');
      tab.addEventListener('click', () => showRequest(request));
      return tab;
    }));
    $('task-tabs').addEventListener('keydown', moveTab);
    $('open-question').addEventListener('click', () => { showRequest(state.request); openDialog('question'); });
    // A link, so it wraps with the sentence it is part of. It opens the pop-up instead of jumping to it.
    $('open-caveats').addEventListener('click', event => { event.preventDefault(); openDialog('caveats'); });
    $('caveats').querySelectorAll('a').forEach(inNewTab);
    document.querySelectorAll('dialog').forEach(dialog => {
      dialog.querySelector('.close').addEventListener('click', () => dialog.close());
      // A click on the dimmed page behind the box closes it.
      dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
    });

    // A picture on each of the three ways to write the figures.
    $('units').querySelectorAll('input').forEach(input => input.nextElementSibling.prepend(icon(input.value)));
    $('zone-select').append(new Option('EcoLogits default', DEFAULT_ZONE), ...DATA.regions.map(region => new Option(region.label, region.code)));
    $('zone-select').value = state.zone;
    $('zone-select').addEventListener('change', event => { state.zone = event.target.value; paint(); });
    $('thinking-select').addEventListener('change', event => { state.thinking = Number(event.target.value); paint(); });
    $('times-select').value = String(state.times);
    $('times-select').addEventListener('change', event => { state.times = Number(event.target.value); paint(); });
    $('extras').addEventListener('submit', event => event.preventDefault());
    $('show-tokens').addEventListener('change', () => paintTokens(shown));
    $('metric').addEventListener('change', event => { state.metric = event.target.value; paint(); });
    $('units').addEventListener('change', event => { state.units = event.target.value; paint(); });
    // The numbers along the top are thinned to fit the width, so they are worked out again when it changes.
    window.addEventListener('resize', paintChart);
  }

  buildControls();
  buildChart();
  buildDetail();
  paint();
})();
