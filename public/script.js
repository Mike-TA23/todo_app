async function loadTasks() {
  const res = await fetch("/tasks/");
  if (res.status === 401) {
    window.location.href = "/login.html";
    return;
  }

  if (!res.ok) {
    throw new Error("Failed to load tasks");
  }
  const tasks = await res.json();
  renderTasks(tasks);
}

function renderTasks(tasks) {
  document
    .querySelectorAll(".task-list")
    .forEach((list) => (list.innerHTML = ""));
  tasks.forEach((task) => {
    const div = document.createElement("div");
    const title = document.createElement("h1");
    const text = document.createElement("p");
    const deadline = document.createElement("p");
    div.className = "task";
    title.textContent = task.title;
    text.textContent = task.text;
    deadline.textContent = task.deadline;
    div.draggable = true;
    // Drag & drop
    div.addEventListener("dragstart", (e) => {
      e.dataTransfer.setData("id", task.id);
    });

    document
      .querySelector(`[data-status="${task.status}"] .task-list`)
      .appendChild(div)
      .append(title, text, deadline);
  });
}

async function addTask() {
  const inputTitle = document.getElementById("new-task-title-input");
  const inputText = document.getElementById("new-task-text-input");
  const inputDeadline = document.getElementById("new-task-deadline-input");
  if (
    !inputTitle.value.trim() ||
    !inputText.value.trim() ||
    !inputDeadline.value.trim()
  )
    return;
  await fetch("/tasks/", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      title: inputTitle.value,
      text: inputText.value,
      deadline: inputDeadline.value,
      status: "pending",
    }),
  });
  inputTitle.value = "";
  inputText.value = "";
  inputDeadline.value = "";
  loadTasks();
}

// Allow dropping tasks
document.querySelectorAll(".column").forEach((col) => {
  col.addEventListener("dragover", (e) => e.preventDefault());
  col.addEventListener("drop", async (e) => {
    const id = e.dataTransfer.getData("id");
    const status = col.dataset.status;
    await fetch(`/tasks/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });
    loadTasks();
  });
});

loadTasks();
