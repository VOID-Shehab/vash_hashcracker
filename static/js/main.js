/* Global helpers shared by every page: loader overlay, reveal-on-scroll
 * animation, mobile nav toggle, and a small error-card builder. */

// ------------------------------------------------------------- loader --
const loaderOverlay = document.getElementById('loaderOverlay');
const loaderText = document.getElementById('loaderText');

function showLoader(text) {
  // shortcut: fallback path only (window.CyberUI in base.html normally handles this
  // first); kept matching its hidden/flex toggle so this never silently no-ops.
  if (loaderText && text) loaderText.textContent = text;
  loaderOverlay?.classList.remove('hidden');
  loaderOverlay?.classList.add('flex');
}
function hideLoader() {
  loaderOverlay?.classList.add('hidden');
  loaderOverlay?.classList.remove('flex');
}

// ---------------------------------------------------------- error card --
function errorCard(message) {
  return `<div class="error-card reveal-pop in-view">⚠️ ${message}</div>`;
}

// -------------------------------------------------------- reveal on load --
function observeReveals(root = document) {
  const targets = root.querySelectorAll('.reveal, .reveal-pop');
  const io = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('in-view');
        io.unobserve(entry.target);
      }
    });
  }, {threshold: 0.1});
  targets.forEach(t => io.observe(t));
}

// Watch for dynamically-inserted result cards too (identify/crack/history pages
// replace #resultArea's innerHTML via fetch, after the initial page load).
function watchDynamicReveals(containerId) {
  const container = document.getElementById(containerId);
  if (!container) return;
  const mo = new MutationObserver(() => observeReveals(container));
  mo.observe(container, {childList: true});
}

document.addEventListener('DOMContentLoaded', () => {
  observeReveals();
  watchDynamicReveals('resultArea');
  watchDynamicReveals('historyArea');

  // Mobile nav toggle
  const navToggle = document.getElementById('navToggle');
  const navLinks = document.getElementById('navLinks');
  navToggle?.addEventListener('click', () => {
    navLinks.classList.toggle('open');
  });
  navLinks?.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
    navLinks.classList.remove('open');
  }));
});
