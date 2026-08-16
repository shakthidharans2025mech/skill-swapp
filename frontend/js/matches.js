document.addEventListener("DOMContentLoaded", () => {
    fetchMatches();
});

async function fetchMatches() {
    const matchContainer = document.getElementById("matchesContainer");
    if (!matchContainer) return;
    
    matchContainer.innerHTML = "<p>Loading your AI matches...</p>";
    
    try {
        const data = await apiFetch("/ai/skillswap-match", {
            headers: getAuthHeaders()
        });
        
        if (!data.matches || data.matches.length === 0) {
            matchContainer.innerHTML = "<p>No perfect matches found yet. Add more skills!</p>";
            return;
        }
        
        let html = "";
        
        if (data.top_match_explanation) {
            html += `<div class="ai-explanation" style="background:#eef; padding:15px; border-radius:8px; margin-bottom:20px;">
                <strong>🤖 Gemini AI Insight:</strong> ${data.top_match_explanation}
            </div>`;
        }
        
        data.matches.forEach(matchData => {
            const user = matchData.user;
            html += `
            <div class="match-card" style="border: 1px solid #ddd; padding: 15px; border-radius: 8px; margin-bottom: 10px;">
                <h3>${user.name}</h3>
                <p><strong>Can Teach You:</strong> ${matchData.can_learn.join(", ")}</p>
                <p><strong>Wants to Learn:</strong> ${matchData.can_teach.join(", ")}</p>
                <button onclick="requestQuest('${user._id}', '${matchData.can_learn[0]}', '${matchData.can_teach[0]}')" style="padding:8px 15px; background:var(--primary); color:white; border:none; border-radius:5px; cursor:pointer;">
                    Request SkillSwap
                </button>
            </div>
            `;
        });
        
        matchContainer.innerHTML = html;
        
    } catch (error) {
        matchContainer.innerHTML = `<p style="color:red">Failed to load matches: ${error.message}</p>`;
    }
}

async function requestQuest(receiverId, learnSkill, teachSkill) {
    if (!learnSkill || !teachSkill) {
        alert("Cannot request without matching skills.");
        return;
    }
    
    try {
        await apiFetch("/quests/", {
            method: "POST",
            headers: getAuthHeaders(),
            body: JSON.stringify({
                receiver_id: receiverId,
                initiator_teaches: teachSkill,
                receiver_teaches: learnSkill,
                time_slots: ["Any"]
            })
        });
        alert("SkillSwap Request Sent successfully!");
    } catch (error) {
        alert("Failed to send request: " + error.message);
    }
}