let currentUser = null;
let currentSkillType = "teach";

document.addEventListener("DOMContentLoaded", async () => {
    try {
        currentUser = await apiFetch("/auth/me", {
            headers: getAuthHeaders()
        });
        renderProfile();
    } catch (error) {
        alert("Please login to view your profile");
        window.location.href = "login.html";
    }
});

function renderProfile() {
    if (!currentUser) return;
    
    // Set basic info if elements exist
    const nameEl = document.getElementById("profileName");
    const deptEl = document.getElementById("profileDept");
    const levelEl = document.getElementById("profileLevel");
    const coinsEl = document.getElementById("profileCoins");
    
    if (nameEl) nameEl.innerText = currentUser.name;
    if (deptEl) deptEl.innerText = currentUser.department || "Student";
    if (levelEl) levelEl.innerText = currentUser.level_title || "Rookie";
    if (coinsEl) coinsEl.innerText = currentUser.coins || 0;
    
    renderSkillsList("teachSkillsList", currentUser.skills_teach);
    renderSkillsList("learnSkillsList", currentUser.skills_learn);
}

function renderSkillsList(listId, skills) {
    const list = document.getElementById(listId);
    if (!list) return;
    
    list.innerHTML = "";
    skills.forEach(skillObj => {
        const skillElement = document.createElement("span");
        skillElement.className = "skill-tag"; // Assuming you have some CSS for this
        skillElement.innerHTML = `
            ${skillObj.skill_name}
            <button onclick="removeSkill('${skillObj.skill_name}', '${listId === 'teachSkillsList' ? 'teach' : 'learn'}')">×</button>
        `;
        list.appendChild(skillElement);
    });
}

function openSkillModal(type) {
    currentSkillType = type;
    document.getElementById("skillModal").classList.add("show");
    document.getElementById("skillInput").focus();
}

function closeSkillModal() {
    document.getElementById("skillModal").classList.remove("show");
    document.getElementById("skillInput").value = "";
}

async function addSkill() {
    const input = document.getElementById("skillInput");
    const skillName = input.value.trim();

    if (skillName === "") {
        alert("Please enter a skill.");
        return;
    }

    const isTeach = currentSkillType === "teach";
    let updatedSkillsTeach = [...(currentUser.skills_teach || [])];
    let updatedSkillsLearn = [...(currentUser.skills_learn || [])];

    if (isTeach) {
        updatedSkillsTeach.push({ skill_name: skillName, level: 1 });
    } else {
        updatedSkillsLearn.push({ skill_name: skillName, level: 1 });
    }

    try {
        const updatedUser = await apiFetch(`/users/${currentUser._id}`, {
            method: "PUT",
            headers: getAuthHeaders(),
            body: JSON.stringify({
                skills_teach: updatedSkillsTeach,
                skills_learn: updatedSkillsLearn
            })
        });
        
        currentUser = updatedUser;
        renderProfile();
        closeSkillModal();
    } catch (error) {
        alert("Failed to add skill: " + error.message);
    }
}

async function removeSkill(skillName, type) {
    const isTeach = type === "teach";
    let updatedSkillsTeach = [...(currentUser.skills_teach || [])];
    let updatedSkillsLearn = [...(currentUser.skills_learn || [])];

    if (isTeach) {
        updatedSkillsTeach = updatedSkillsTeach.filter(s => s.skill_name !== skillName);
    } else {
        updatedSkillsLearn = updatedSkillsLearn.filter(s => s.skill_name !== skillName);
    }

    try {
        const updatedUser = await apiFetch(`/users/${currentUser._id}`, {
            method: "PUT",
            headers: getAuthHeaders(),
            body: JSON.stringify({
                skills_teach: updatedSkillsTeach,
                skills_learn: updatedSkillsLearn
            })
        });
        
        currentUser = updatedUser;
        renderProfile();
    } catch (error) {
        alert("Failed to remove skill: " + error.message);
    }
}

function editProfile() {
    alert("Profile editing is now connected! You can update your skills.");
}