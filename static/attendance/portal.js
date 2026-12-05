const passwordToggle = document.querySelector("[data-password-toggle]");
if (passwordToggle) {
  const password = document.getElementById(passwordToggle.getAttribute("aria-controls"));
  const icon = passwordToggle.querySelector(".icon");

  passwordToggle.hidden = false;
  passwordToggle.addEventListener("click", () => {
    const isVisible = password.type === "text";
    password.type = isVisible ? "password" : "text";
    passwordToggle.setAttribute("aria-label", isVisible ? "Show password" : "Hide password");
    icon.textContent = isVisible ? "visibility" : "visibility_off";
  });
}

const attendanceSheet = document.querySelector("[data-attendance-sheet]");
if (attendanceSheet) {
  const presentOptions = attendanceSheet.querySelectorAll('input[type="radio"][value="P"]');
  const markAll = attendanceSheet.querySelector("[data-mark-all]");
  const markCount = attendanceSheet.querySelector("[data-mark-count]");

  function showMarkCount() {
    const marked = attendanceSheet.querySelectorAll('input[type="radio"]:checked').length;
    markCount.textContent = `${marked} of ${presentOptions.length} marked`;
  }

  markAll.hidden = false;
  markAll.addEventListener("click", () => {
    for (const option of presentOptions) {
      option.checked = true;
    }
    showMarkCount();
  });

  attendanceSheet.addEventListener("change", showMarkCount);
  showMarkCount();
}
