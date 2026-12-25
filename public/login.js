const form = document.getElementById("login-form");

form.addEventListener("submit", async (event) => {
    event.preventDefault();

    const response = await fetch("/users/login", {
        method: "POST",
        body: new URLSearchParams(new FormData(form))
    });

    if (!response.ok) {
        document.getElementById("error").textContent =
            "Login failed";
        return;
    }
    
    window.location.href = "/";
});