/** The printed page names the address that was open, with its filters, and the day of printing. */
addEventListener('beforeprint', () => {
  document.querySelector('[data-address]')!.textContent = location.href.split('#')[0]!;
  const date = document.querySelector<HTMLElement>('[data-date]')!;
  const today = new Intl.DateTimeFormat('en-ZA', { day: 'numeric', month: 'long', year: 'numeric' }).format(new Date());
  date.textContent = `${date.dataset.date} ${today}`;
});
