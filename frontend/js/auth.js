const registerForm = document.getElementById("registerForm");

if (registerForm) {
    registerForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const name = document.getElementById("name").value.trim();
        const email = document.getElementById("email").value.trim().toLowerCase();
        const password = document.getElementById("password").value;
        const department = document.getElementById("department").value;
        const year = parseInt(document.getElementById("year").value);
        
        // Parse skills
        const teachSkillsRaw = document.getElementById("teachSkills").value;
        const learnSkillsRaw = document.getElementById("learnSkills").value;
        
        const skills_teach = teachSkillsRaw
            .split(",")
            .map(s => s.trim())
            .filter(Boolean)
            .map(skill_name => ({ skill_name, level: 3 }));

        const skills_learn = learnSkillsRaw
            .split(",")
            .map(s => s.trim())
            .filter(Boolean)
            .map(skill_name => ({ skill_name, level: 1 }));
        
        // Parse availability slot
        const availDays = document.getElementById("availDays").value;
        const availTime = document.getElementById("availTime").value;
        let start_time = "17:00";
        let end_time = "20:00";
        if (availTime.includes("-")) {
            const parts = availTime.split("-");
            start_time = parts[0];
            end_time = parts[1];
        }

        const availability = [
            {
                day: availDays,
                start_time: start_time,
                end_time: end_time
            }
        ];

        const payload = {
            name,
            email,
            password,
            department,
            year,
            skills_teach,
            skills_learn,
            availability
        };

        try {
            await apiFetch("/auth/signup", {
                method: "POST",
                headers: getAuthHeaders(),
                body: JSON.stringify(payload)
            });
            alert("Registration successful! Please login.");
            window.location.href = "login.html";
        } catch (error) {
            alert(`Registration failed: ${error.message}`);
        }
    });
}

const loginForm = document.getElementById("loginForm");

if (loginForm) {
    loginForm.addEventListener("submit", async function (event) {
        event.preventDefault();

        const email = document.getElementById("loginEmail").value.trim().toLowerCase();
        const password = document.getElementById("loginPassword").value;

        try {
            const formData = new URLSearchParams();
            formData.append("username", email);
            formData.append("password", password);
            
            const response = await apiFetch("/auth/login", {
                method: "POST",
                headers: { "Content-Type": "application/x-www-form-urlencoded" },
                body: formData.toString()
            });
            
            localStorage.setItem("access_token", response.access_token);
            alert("Login successful!");
            window.location.href = "dashboard.html";
        } catch (error) {
            alert(`Login failed: ${error.message}`);
        }
    });
}