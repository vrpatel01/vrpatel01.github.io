// Browser diagnostics, not site code. Only compare solid, opaque colours.
() => {
  const luminance = colour => {
    const match = colour.match(/^rgb\((\d+), (\d+), (\d+)\)$/);
    if (!match) return null;
    const [r, g, b] = match.slice(1).map(Number).map(n => n / 255)
      .map(n => n <= 0.04045 ? n / 12.92 : ((n + 0.055) / 1.055) ** 2.4);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  let compared = 0, lowContrast = 0, smallTargets = 0;
  for (const el of document.body.querySelectorAll('*')) {
    if (!(el instanceof HTMLElement) || !el.checkVisibility({opacityProperty: true, visibilityProperty: true})) continue;
    if (el.closest('details:not([open])') && el.tagName !== 'SUMMARY') continue;
    const rect = el.getBoundingClientRect();
    if (!rect.width || !rect.height || rect.right <= 0) continue;
    const style = getComputedStyle(el);
    const inlineLink = el.matches('a') && style.display === 'inline' && el.closest('p, li, dd, blockquote');
    if (el.matches('button, summary, a[href]') && !inlineLink && (rect.height < 44 || rect.width < 44)) smallTargets++;
    if (![...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent.trim())) continue;
    const fg = luminance(style.color);
    if (fg === null) continue;
    for (let ancestor = el; ancestor; ancestor = ancestor.parentElement) {
      const layer = getComputedStyle(ancestor);
      if (layer.backgroundImage !== 'none' || layer.opacity !== '1') break;
      if (layer.backgroundColor === 'rgba(0, 0, 0, 0)') continue;
      const bg = luminance(layer.backgroundColor);
      if (bg === null) break;
      const ratio = (Math.max(fg, bg) + 0.05) / (Math.min(fg, bg) + 0.05);
      const px = parseFloat(style.fontSize);
      const large = px >= 24 || (px >= 18.667 && Number(style.fontWeight) >= 700);
      if (ratio < (large ? 3 : 4.5)) lowContrast++;
      compared++;
      break;
    }
  }
  return {compared, lowContrast, smallTargets};
}
