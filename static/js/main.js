// ── Navigation ─────────────────────────────────────────────
function toggleMobile() {
  const sidebar = document.getElementById('mobileSidebar');
  const overlay = document.getElementById('mobileOverlay');
  if (sidebar && overlay) {
    const open = sidebar.classList.toggle('open');
    overlay.classList.toggle('hidden', !open);
  }
}

function toggleUserMenu() {
  const menu = document.getElementById('userDropdown');
  if (menu) menu.classList.toggle('hidden');
}

// Close user menu on outside click
document.addEventListener('click', function(e) {
  const menu   = document.getElementById('userDropdown');
  const trigger= document.querySelector('.user-menu');
  if (menu && trigger && !trigger.contains(e.target)) {
    menu.classList.add('hidden');
  }
});

// ── Flash messages auto-dismiss ────────────────────────────
setTimeout(function() {
  const container = document.getElementById('flashContainer');
  if (container) {
    container.style.transition = 'opacity 0.4s ease';
    container.style.opacity = '0';
    setTimeout(() => container.remove(), 400);
  }
}, 4000);

// ── Add page enter animation ────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
  document.body.style.opacity = '0';
  document.body.style.transition = 'opacity 0.25s ease';
  requestAnimationFrame(() => {
    document.body.style.opacity = '1';
  });
});
