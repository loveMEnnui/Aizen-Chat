async function checkAuth() {
  try {
    const res = await fetch("/api/me");
    const data = await res.json();

    if (data.logged_in && data.user) {
      const authLink = document.getElementById("auth-link");
      if (window.location.pathname.endsWith("login.html")) {
        window.location.href = "/";
        return;
        }
      if (!authLink) return;



      
      authLink.outerHTML = `
        <div class="user-profile" style="display: flex; align-items: center; gap: 8px;">
          <img 
            src="${data.user.avatar_url}" 
            alt="${data.user.display_name}" 
            style="width: 28px; height: 28px; border-radius: 50%;"
          >
          <span>${data.user.display_name}</span>
          <a href="/auth/logout" style="margin-left: 8px; font-size: 0.85rem;">Logout</a>
        </div>
      `;
    }
  } catch (err) {
    console.error("Failed to fetch auth status:", err);
  }
}

document.addEventListener("DOMContentLoaded", checkAuth);
