/** Changes the kind of report, the month and the ward on /explore/, and keeps the choice in the address. */
import { strength } from '../lib/shade';
import type { Mark } from '../lib/types';
import type { ExploreFile } from '../pages/explore/[kind].json';

const MARKS: Record<string, Mark> = { a: 'above', w: 'within', b: 'below', p: 'provisional', h: 'hidden', m: 'missing' };
const STEP = 900;

class ExploreMap extends HTMLElement {
  private words!: Record<string, string>;
  private file: ExploreFile | null = null;
  private files = new Map<string, Promise<ExploreFile>>();
  private kind = '';
  private at = 0;
  private ward = '';
  private timer = 0;
  private narrow = matchMedia('(max-width: 1200px)');
  private still = matchMedia('(prefers-reduced-motion: reduce)');

  private one<T extends Element = HTMLElement>(css: string): T {
    return this.querySelector<T>(css)!;
  }

  async connectedCallback(): Promise<void> {
    if (!this.dataset.kind) return;
    this.words = JSON.parse(this.dataset.words!) as Record<string, string>;
    const asked = new URLSearchParams(location.search);
    const radio = this.radios().find((r) => r.value === asked.get('kind') && !r.disabled);
    if (radio) radio.checked = true;
    this.kind = radio?.value ?? this.dataset.kind;
    const ward = asked.get('ward')?.padStart(3, '0') ?? '';
    this.ward = ward && this.one(`option[value="${CSS.escape(ward)}"]`) ? ward : '';
    if (!(await this.load())) return;
    this.at = this.month(asked.get('month')) ?? this.month(this.dataset.month!) ?? 0;
    this.querySelectorAll<HTMLElement>('[data-needs-script]').forEach((part) => (part.hidden = false));
    this.listen();
    this.button();
    this.whole(false);
    this.narrow.addEventListener('change', () => this.whole(false));
    // A ward that lies outside the frame is only visible with the whole city.
    if (this.ward) this.show(this.ward);
    this.draw();
  }

  private radios = () => [...this.querySelectorAll<HTMLInputElement>('input[name="kind"]')];
  private month(wanted: string | null): number | null {
    const i = this.file!.months.findIndex((m) => m.slice(0, 7) === wanted);
    return i < 0 ? null : i;
  }

  private async load(): Promise<boolean> {
    const { kind } = this;
    if (!this.files.has(kind)) this.files.set(kind, fetch(`/explore/${kind}.json`).then((r) => r.json() as Promise<ExploreFile>));
    try {
      const file = await this.files.get(kind)!;
      if (kind === this.kind) this.file = file; // a later choice wins
      return true;
    } catch {
      this.files.delete(kind);
      return false;
    }
  }

  private listen(): void {
    for (const radio of this.radios()) {
      radio.addEventListener('change', async () => {
        this.kind = radio.value;
        if (await this.load()) this.draw();
      });
    }
    this.one('#month').addEventListener('input', (event) => {
      this.stop();
      this.at = Number((event.target as HTMLInputElement).value);
      this.draw();
    });
    this.one('#ward').addEventListener('change', (event) => {
      this.ward = (event.target as HTMLSelectElement).value;
      this.show(this.ward);
      this.draw();
    });
    this.one('#play').addEventListener('click', () => (this.still.matches ? this.next() : this.timer ? this.stop() : this.play()));
    this.still.addEventListener('change', () => this.stop());
    this.one('.view').addEventListener('click', () => {
      this.whole(this.one('.map').getAttribute('viewBox') !== this.one('.map').getAttribute('data-whole'));
      this.leader();
    });
    this.one('[data-table]').addEventListener('click', () => (this.one<HTMLDetailsElement>('details').open = true));
    this.one('.wards').addEventListener('click', (event) => {
      const link = (event.target as Element).closest<SVGAElement>('a[data-code]');
      const plain = event instanceof MouseEvent && !event.ctrlKey && !event.metaKey && !event.shiftKey;
      if (!link || !plain) return;
      event.preventDefault();
      this.ward = link.dataset.code!;
      this.draw();
    });
    addEventListener('resize', () => this.leader());
  }

  /** Time never moves by itself: a reader presses Play. With reduced motion, a press moves one month. */
  private play(): void {
    if (this.at >= this.file!.months.length - 1) this.at = 0;
    this.timer = window.setInterval(() => {
      this.next();
      if (this.at >= this.file!.months.length - 1) this.stop();
    }, STEP);
    this.button();
    this.draw();
  }
  private stop(): void {
    clearInterval(this.timer);
    this.timer = 0;
    this.button();
  }
  private next(): void {
    this.at = (this.at + 1) % this.file!.months.length;
    this.draw();
  }
  private button(): void {
    this.one('#play').textContent = this.words[this.still.matches ? 'next' : this.timer ? 'pause' : 'play']!;
    // A screen reader would read every step of the film.
    this.one('.answer > div').setAttribute('aria-live', this.timer ? 'off' : 'polite');
  }

  private whole(all: boolean): void {
    const map = this.one('.map');
    const near = this.narrow.matches ? 'data-narrow' : 'data-near';
    map.setAttribute('viewBox', map.getAttribute(all ? 'data-whole' : near)!);
    this.one('.view').textContent = this.words[all ? 'near' : 'whole']!;
  }
  private show(code: string): void {
    const centre = this.one(`option[value="${CSS.escape(code)}"]`)?.dataset.centre?.split(' ').map(Number);
    if (!centre) return;
    const [, , width, height] = this.one('.map').getAttribute('data-near')!.split(' ').map(Number);
    if (centre[0]! < 0 || centre[0]! > width! || centre[1]! < 0 || centre[1]! > height!) this.whole(true);
  }

  private draw(): void {
    const { months, provisional, wards } = this.file!;
    const { at, words } = this;
    const when = new Intl.DateTimeFormat(document.documentElement.lang, { month: 'long', year: 'numeric', timeZone: 'UTC' }).format(new Date(months[at]!));
    const totals = months.map(() => 0);

    for (const link of this.querySelectorAll<SVGAElement>('.wards a')) {
      const code = link.dataset.code!;
      const [marks, reports, ratios] = wards[code] ?? ['', [], []];
      const mark = MARKS[marks[at]!] ?? 'missing';
      const ratio = ratios[at] ?? null;
      link.querySelector('path')!.setAttribute('class', strength(mark, ratio));
      reports.forEach((n, i) => (totals[i]! += n ?? 0));
      const cells = this.querySelectorAll(`[data-row="${code}"] td`);
      const count = reports[at];
      cells[0]!.textContent = count == null ? words.hiddenCount! : String(count);
      cells[1]!.textContent = ratio === null ? (mark === 'hidden' ? words.hiddenCount! : words.noFigure!) : ratio.toFixed(1);
      cells[2]!.textContent = words[mark]!;
    }
    const label = this.radios().find((r) => r.value === this.kind)!.nextElementSibling!.textContent!;
    this.one('caption').textContent = `${label}, ${when}`;

    const most = Math.max(...totals, 1);
    this.querySelectorAll<HTMLElement>('.bars i').forEach((bar, i) => {
      bar.style.height = `${(100 * totals[i]!) / most}%`;
      bar.classList.toggle('now', i === at);
    });
    const slider = this.one<HTMLInputElement>('#month');
    slider.value = String(at);
    slider.setAttribute('aria-valuetext', provisional[at] ? `${when}. ${words.provisional}` : when);
    this.one('.when').textContent = when;
    const note = this.one('.note');
    note.dataset.usual ??= note.textContent!;
    note.textContent = provisional[at] ? words.provisional! : note.dataset.usual;

    this.card();
    const address = new URLSearchParams({ kind: this.kind, month: months[at]!.slice(0, 7), ...(this.ward && { ward: String(Number(this.ward)) }) });
    history.replaceState(null, '', `?${address}${location.hash}`);
    this.querySelectorAll<HTMLAnchorElement>('[data-row] a').forEach((link) => (link.search = `?kind=${this.kind}`));
  }

  private card(): void {
    const { ward, at } = this;
    const link = ward ? this.one<SVGAElement>(`.wards a[data-code="${ward}"]`) : null;
    this.one<HTMLSelectElement>('#ward').value = ward;
    this.one('.chosen').setAttribute('d', link?.querySelector('path')?.getAttribute('d') ?? '');
    this.one('.answer').hidden = !link;
    this.one('.empty').hidden = !!link;
    this.leader();
    if (!link) return;
    const [marks, , ratios] = this.file!.wards[ward] ?? ['', [], []];
    const ratio = ratios[at] ?? null;
    this.one('.name').textContent = link.querySelector('title')!.textContent;
    this.one('.figure').hidden = ratio === null;
    this.one('.figure strong').textContent = ratio === null ? '' : `${ratio.toFixed(1)}x`;
    this.one('.says').textContent = this.words[MARKS[marks[at]!] ?? 'missing']!;
    this.one<HTMLAnchorElement>('.answer a').href = `${link.href.baseVal}?kind=${this.kind}`;
    this.one<HTMLAnchorElement>('.linked').href = `${link.href.baseVal}connections/`;
    this.one<HTMLAnchorElement>('.compare').href = `/compare/?wards=${Number(ward)}&kind=${this.kind}`;
    this.one<HTMLAnchorElement>('.how').href = `${link.href.baseVal}proof/${this.kind.replaceAll('_', '-')}/`;

    const top = Math.max(2, ...ratios.map((r) => r ?? 0));
    const x = (i: number) => 5 + (i * 160) / Math.max(1, ratios.length - 1);
    const y = (r: number) => 45 - (r * 40) / top;
    let joined = false;
    let d = '';
    ratios.forEach((r, i) => {
      if (r !== null) d += joined ? `L${x(i)} ${y(r)}` : `M${x(i)} ${y(r)}h0`;
      joined = r !== null;
    });
    this.one('.trend .line').setAttribute('d', d);
    this.one('.trend .one').setAttribute('d', `M5 ${y(1)}H165`);
    const dot = this.one('.trend circle');
    dot.setAttribute('r', ratio === null ? '0' : '4.5');
    dot.setAttribute('cx', String(x(at)));
    dot.setAttribute('cy', String(y(ratio ?? 0)));
  }

  /** The line from the ward to its card. Only on a wide screen, where the card lies on the map. */
  private leader(): void {
    const path = this.one('.leader path');
    const ward = this.ward && this.one(`.wards a[data-code="${this.ward}"] path`);
    if (!ward) return path.setAttribute('d', '');
    const [stage, card, shape] = [this.one('.stage'), this.one('.card'), ward].map((el) => el.getBoundingClientRect());
    const from = [shape!.x + shape!.width / 2 - stage!.x, shape!.y + shape!.height / 2 - stage!.y];
    const y = Math.min(Math.max(from[1]!, card!.top - stage!.top + 12), card!.bottom - stage!.top - 12);
    path.setAttribute('d', from[0]! < card!.left ? `M${from.join(' ')}L${card!.left - stage!.left} ${y}` : '');
  }
}

customElements.define('explore-map', ExploreMap);
