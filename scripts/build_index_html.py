import os
import re

base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
orig_html_path = os.path.join(base_dir, 'frontend', 'test_original.html')
target_html_path = os.path.join(base_dir, 'frontend', 'index.html')

with open(orig_html_path, 'r', encoding='utf-8') as f:
    base_html = f.read()

# 1. Update <head>
head_tags = '''  <meta http-equiv="Cache-Control" content="no-cache, no-store, must-revalidate" />
  <meta http-equiv="Pragma" content="no-cache" />
  <meta http-equiv="Expires" content="0" />
  <script type="module" crossorigin src="/assets/index-BjpYy6M3.js"></script>
  <link rel="stylesheet" crossorigin href="/assets/index-D1NQNVm0.css">
  <link rel="stylesheet" href="/index.css">
  <link rel="stylesheet" href="/assets/role-auth.css">
  <script type="module" src="/assets/role-auth.js"></script>'''

base_html = re.sub(
    r'<script type="module" crossorigin src="/assets/index-BjpYy6M3\.js"></script>\s*<link rel="stylesheet" crossorigin href="/assets/index-D1NQNVm0\.css">\s*<link rel="stylesheet" href="/index\.css">',
    head_tags,
    base_html
)

# 2. Add nav elements to nav-right
nav_extra = '''      <!-- Current Role Pill Badge -->
      <div class="nav-user-badge-container" id="nav-user-badge-container">
        <span id="nav-user-role-badge" class="nav-user-role-badge">👤 Reviewer</span>
      </div>

      <!-- Manager Approval Button (only visible for Manager) -->
      <button id="nav-approve-btn" class="nav-btn nav-approve-btn hidden" title="Approve P&amp;ID Drawing">
        <span>✅ Approve Drawing</span>
      </button>

      <!-- Logout Button -->
      <button id="nav-logout-btn" class="nav-btn nav-logout-btn" title="Sign out / Switch Role">
        <span>🚪 Logout</span>
      </button>
    </div>'''

base_html = base_html.replace('    </div>\n  </header>', nav_extra + '\n  </header>')

# 3. Add login view and originator view directly inside <body>
views_html = '''
  <!-- ================= VIEW 1: A.D.V.S LOGIN SCREEN (Matching Login_Page.svg) ================= -->
  <div id="view-login" class="app-view login-view">
    <div class="advs-login-container">
      <!-- Left Hero Artwork Panel -->
      <div class="login-hero-pane">
        <img src="assets/login-artwork.jpg" alt="Industrial Control Room" class="login-hero-img" />
      </div>

      <!-- Right Login Form Panel -->
      <div class="login-form-pane">
        <div class="login-form-card">
          <!-- ADVS Branding -->
          <div class="advs-brand-header">
            <h1 class="advs-brand-title">A.D.V.S</h1>
            <p class="advs-brand-sub">Automated Drawing Validation System</p>
          </div>

          <div class="login-welcome-box">
            <h2 class="login-welcome-title">Welcome Back</h2>
            <p class="login-welcome-sub">Please enter your credentials</p>
          </div>

          <!-- Login / Sign-up Segmented Pill -->
          <div class="login-tabs-wrapper">
            <button type="button" class="login-tab-btn active" id="login-tab-login">Login</button>
            <button type="button" class="login-tab-btn" id="login-tab-signup">Sign Up</button>
          </div>

          <!-- Credentials Form -->
          <form id="advs-login-form" class="advs-login-form" autocomplete="off">
            <div class="login-field-group">
              <label for="login-username-input" class="login-field-label">Username</label>
              <input type="text" id="login-username-input" class="login-text-input" placeholder="Enter Username" required />
            </div>

            <div class="login-field-group">
              <label for="login-password-input" class="login-field-label">Password</label>
              <input type="password" id="login-password-input" class="login-text-input" placeholder="Enter Password" required />
            </div>

            <div id="login-alert" class="login-alert hidden"></div>

            <button type="submit" id="login-submit-btn" class="login-submit-btn">
              <span>Continue &rarr;</span>
            </button>
          </form>
        </div>
      </div>
    </div>
  </div>

'''

base_html = base_html.replace('<body>', '<body>\n' + views_html)

with open(target_html_path, 'w', encoding='utf-8') as f:
    f.write(base_html)

print('frontend/index.html created successfully!')

