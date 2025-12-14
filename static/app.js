const API_URL = "http://localhost:5000/api"
const currentView = "feed"
let authToken = localStorage.getItem("authToken")
let currentUser = JSON.parse(localStorage.getItem("currentUser") || "null")

// Initialize app
document.addEventListener("DOMContentLoaded", () => {
  if (authToken && currentUser) {
    showMainContent()
    showFeed()
  } else {
    showAuth()
  }

  setupEventListeners()
})

function setupEventListeners() {
  // Login form
  document.getElementById("login-form").addEventListener("submit", async (e) => {
    e.preventDefault()
    const username = document.getElementById("login-username").value
    const password = document.getElementById("login-password").value
    await login(username, password)
  })

  // Signup form
  document.getElementById("signup-form").addEventListener("submit", async (e) => {
    e.preventDefault()
    const username = document.getElementById("signup-username").value
    const email = document.getElementById("signup-email").value
    const password = document.getElementById("signup-password").value
    await signup(username, email, password)
  })

  // Create post form
  document.getElementById("create-post-form").addEventListener("submit", async (e) => {
    e.preventDefault()
    const fileInput = document.getElementById("post-image-file")
    const caption = document.getElementById("post-caption").value

    if (!fileInput.files || fileInput.files.length === 0) {
      alert("Please select an image")
      return
    }

    await createPost(fileInput.files[0], caption)
  })

  document.getElementById("post-image-file").addEventListener("change", (e) => {
    const file = e.target.files[0]
    if (file) {
      const reader = new FileReader()
      reader.onload = (event) => {
        document.getElementById("preview-img").src = event.target.result
        document.getElementById("image-preview").classList.remove("hidden")
      }
      reader.readAsDataURL(file)
    }
  })

  let searchTimeout
  document.getElementById("search-input").addEventListener("input", (e) => {
    clearTimeout(searchTimeout)
    searchTimeout = setTimeout(() => {
      searchUsers(e.target.value)
    }, 300)
  })
}

// Authentication functions
async function login(username, password) {
  try {
    const response = await fetch(`${API_URL}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    })

    const data = await response.json()

    if (response.ok) {
      authToken = data.token
      currentUser = data.user
      localStorage.setItem("authToken", authToken)
      localStorage.setItem("currentUser", JSON.stringify(currentUser))
      showMainContent()
      showFeed()
    } else {
      alert(data.message)
    }
  } catch (error) {
    alert("Login failed. Please try again.")
  }
}

async function signup(username, email, password) {
  try {
    const response = await fetch(`${API_URL}/signup`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, email, password }),
    })

    const data = await response.json()

    if (response.ok) {
      alert("Account created successfully! Please login.")
      showLogin()
    } else {
      alert(data.message)
    }
  } catch (error) {
    alert("Signup failed. Please try again.")
  }
}

function logout() {
  authToken = null
  currentUser = null
  localStorage.removeItem("authToken")
  localStorage.removeItem("currentUser")
  showAuth()
}

function getCurrentUserId() {
  return currentUser?.id
}

// View management
function showAuth() {
  document.getElementById("auth-container").classList.remove("hidden")
  document.getElementById("main-content").classList.add("hidden")
  document.getElementById("navbar").classList.add("hidden")
}

function showMainContent() {
  document.getElementById("auth-container").classList.add("hidden")
  document.getElementById("main-content").classList.remove("hidden")
  document.getElementById("navbar").classList.remove("hidden")
}

function showLogin() {
  document.getElementById("login-form").classList.remove("hidden")
  document.getElementById("signup-form").classList.add("hidden")
}

function showSignup() {
  document.getElementById("login-form").classList.add("hidden")
  document.getElementById("signup-form").classList.remove("hidden")
}

function showView(viewId) {
  document.querySelectorAll(".view").forEach((view) => view.classList.add("hidden"))
  document.getElementById(viewId).classList.remove("hidden")
}

// Feed functions
async function showFeed() {
  showView("feed-view")
  await loadFeed()
}

async function loadFeed() {
  try {
    const response = await fetch(`${API_URL}/feed`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    const posts = await response.json()
    renderPosts(posts, "feed-posts")
  } catch (error) {
    console.error("Failed to load feed:", error)
  }
}

function renderPosts(posts, containerId) {
  const container = document.getElementById(containerId)

  if (posts.length === 0) {
    container.innerHTML =
      '<p style="text-align: center; color: #8e8e8e;">No posts yet. Follow users or create your first post!</p>'
    return
  }

  container.innerHTML = posts
    .map(
      (post) => `
        <div class="post-card">
            <div class="post-header">
                <a href="#" class="post-author" onclick="showProfile(${post.user_id}); return false;">
                    ${post.username}
                </a>
            </div>
            <img src="${post.image_url}" alt="Post" class="post-image" onerror="this.src='https://via.placeholder.com/600x600?text=Image+Not+Found'">
            <div class="post-actions">
                <button class="action-btn ${post.user_liked ? "liked" : ""}" onclick="toggleLike(${post.id}, ${post.user_liked})">
                    ${post.user_liked ? "❤️" : "🤍"}
                </button>
                <button class="action-btn" onclick="showPostDetail(${post.id})">💬</button>
            </div>
            <div class="post-stats">
                ${post.like_count} ${post.like_count === 1 ? "like" : "likes"}
            </div>
            ${
              post.caption
                ? `
                <div class="post-caption">
                    <span class="username">${post.username}</span>
                    ${post.caption}
                </div>
            `
                : ""
            }
            <div class="post-comments-link" onclick="showPostDetail(${post.id})">
                View all ${post.comment_count || 0} comments
            </div>
        </div>
    `,
    )
    .join("")
}

// Post functions
async function showCreatePost() {
  showView("create-post-view")
  document.getElementById("create-post-form").reset()
  document.getElementById("image-preview").classList.add("hidden")
}

async function createPost(imageFile, caption) {
  try {
    const formData = new FormData()
    formData.append("image", imageFile)
    formData.append("caption", caption)

    const response = await fetch(`${API_URL}/posts`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${authToken}`,
      },
      body: formData,
    })

    if (response.ok) {
      alert("Post created successfully!")
      showFeed()
    } else {
      const data = await response.json()
      alert(data.message)
    }
  } catch (error) {
    alert("Failed to create post. Please try again.")
  }
}

async function showPostDetail(postId) {
  showView("post-detail-view")

  try {
    const response = await fetch(`${API_URL}/posts/${postId}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    const post = await response.json()

    const container = document.getElementById("post-detail-content")
    container.innerHTML = `
            <div class="post-detail">
                <div class="post-header">
                    <a href="#" class="post-author" onclick="showProfile(${post.user_id}); return false;">
                        ${post.username}
                    </a>
                </div>
                <img src="${post.image_url}" alt="Post" class="post-image" onerror="this.src='https://via.placeholder.com/600x600?text=Image+Not+Found'">
                <div class="post-actions">
                    <button class="action-btn ${post.user_liked ? "liked" : ""}" onclick="toggleLike(${post.id}, ${post.user_liked}); setTimeout(() => showPostDetail(${post.id}), 500)">
                        ${post.user_liked ? "❤️" : "🤍"}
                    </button>
                </div>
                <div class="post-stats">
                    ${post.like_count} ${post.like_count === 1 ? "like" : "likes"}
                </div>
                ${
                  post.caption
                    ? `
                    <div class="post-caption">
                        <span class="username">${post.username}</span>
                        ${post.caption}
                    </div>
                `
                    : ""
                }
                <div class="comments-section">
                    <h3>Comments</h3>
                    ${
                      post.comments
                        .map(
                          (comment) => `
                        <div class="comment">
                            <span class="username">${comment.username}</span>
                            ${comment.comment_text}
                        </div>
                    `,
                        )
                        .join("") || '<p style="color: #8e8e8e; font-size: 14px;">No comments yet.</p>'
                    }
                </div>
                <form class="add-comment-form" onsubmit="addComment(event, ${post.id})">
                    <input type="text" placeholder="Add a comment..." required>
                    <button type="submit">Post</button>
                </form>
            </div>
        `
  } catch (error) {
    console.error("Failed to load post:", error)
  }
}

async function toggleLike(postId, isLiked) {
  try {
    const url = isLiked ? `${API_URL}/posts/${postId}/unlike` : `${API_URL}/posts/${postId}/like`
    const method = isLiked ? "DELETE" : "POST"

    await fetch(url, {
      method,
      headers: { Authorization: `Bearer ${authToken}` },
    })

    // Reload current view
    if (currentView === "feed") {
      loadFeed()
    }
  } catch (error) {
    console.error("Failed to toggle like:", error)
  }
}

async function addComment(event, postId) {
  event.preventDefault()
  const input = event.target.querySelector("input")
  const commentText = input.value

  try {
    const response = await fetch(`${API_URL}/posts/${postId}/comments`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Authorization: `Bearer ${authToken}`,
      },
      body: JSON.stringify({ comment_text: commentText }),
    })

    if (response.ok) {
      showPostDetail(postId)
    }
  } catch (error) {
    console.error("Failed to add comment:", error)
  }
}

// Profile functions
async function showProfile(userId) {
  showView("profile-view")

  try {
    const response = await fetch(`${API_URL}/profile/${userId}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    const profile = await response.json()

    const container = document.getElementById("profile-content")
    container.innerHTML = `
            <div class="profile-header">
                <div class="profile-info">
                    <div class="profile-avatar">
                        ${profile.username.charAt(0).toUpperCase()}
                    </div>
                    <div class="profile-details">
                        <h2>${profile.username}</h2>
                        <div class="profile-stats">
                            <div class="profile-stat"><strong>${profile.posts.length}</strong> posts</div>
                            <div class="profile-stat"><strong>${profile.follower_count}</strong> followers</div>
                            <div class="profile-stat"><strong>${profile.following_count}</strong> following</div>
                        </div>
                        ${
                          !profile.is_own_profile
                            ? `
                            <button class="follow-btn ${profile.is_following ? "following" : ""}" 
                                    onclick="toggleFollow(${userId}, ${profile.is_following})">
                                ${profile.is_following ? "Unfollow" : "Follow"}
                            </button>
                        `
                            : ""
                        }
                    </div>
                </div>
            </div>
            <div class="profile-posts">
                ${
                  profile.posts
                    .map(
                      (post) => `
                    <div class="profile-post" onclick="showPostDetail(${post.id})">
                        <img src="${post.image_url}" alt="Post" onerror="this.src='https://via.placeholder.com/300?text=Image'">
                    </div>
                `,
                    )
                    .join("") || '<p style="text-align: center; color: #8e8e8e; grid-column: 1/-1;">No posts yet.</p>'
                }
            </div>
        `
  } catch (error) {
    console.error("Failed to load profile:", error)
  }
}

async function toggleFollow(userId, isFollowing) {
  try {
    const url = isFollowing ? `${API_URL}/unfollow/${userId}` : `${API_URL}/follow/${userId}`
    const method = isFollowing ? "DELETE" : "POST"

    await fetch(url, {
      method,
      headers: { Authorization: `Bearer ${authToken}` },
    })

    showProfile(userId)
  } catch (error) {
    console.error("Failed to toggle follow:", error)
  }
}

async function showSearch() {
  showView("search-view")
  document.getElementById("search-input").value = ""
  document.getElementById("search-results").innerHTML =
    '<p style="text-align: center; color: #8e8e8e;">Search for users to follow</p>'
}

async function searchUsers(query) {
  if (!query || query.trim().length === 0) {
    document.getElementById("search-results").innerHTML =
      '<p style="text-align: center; color: #8e8e8e;">Search for users to follow</p>'
    return
  }

  try {
    const response = await fetch(`${API_URL}/users/search?q=${encodeURIComponent(query)}`, {
      headers: { Authorization: `Bearer ${authToken}` },
    })

    const users = await response.json()

    const resultsContainer = document.getElementById("search-results")

    if (users.length === 0) {
      resultsContainer.innerHTML = '<p style="text-align: center; color: #8e8e8e;">No users found</p>'
      return
    }

    resultsContainer.innerHTML = users
      .map(
        (user) => `
          <div class="search-result-item">
            <div class="search-result-info" onclick="showProfile(${user.id})">
              <div class="search-result-avatar">
                ${user.username.charAt(0).toUpperCase()}
              </div>
              <div>
                <div class="search-result-username">${user.username}</div>
                <div class="search-result-email">${user.email}</div>
              </div>
            </div>
            <button class="follow-btn ${user.is_following ? "following" : ""}" 
                    onclick="toggleFollowFromSearch(${user.id}, ${user.is_following}, '${query}')">
              ${user.is_following ? "Unfollow" : "Follow"}
            </button>
          </div>
        `,
      )
      .join("")
  } catch (error) {
    console.error("Failed to search users:", error)
  }
}

async function toggleFollowFromSearch(userId, isFollowing, query) {
  try {
    const url = isFollowing ? `${API_URL}/unfollow/${userId}` : `${API_URL}/follow/${userId}`
    const method = isFollowing ? "DELETE" : "POST"

    await fetch(url, {
      method,
      headers: { Authorization: `Bearer ${authToken}` },
    })

    // Refresh search results
    searchUsers(query)
  } catch (error) {
    console.error("Failed to toggle follow:", error)
  }
}

function goBack() {
  showFeed()
}
