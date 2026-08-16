const sessionForm =
    document.getElementById("sessionForm");

const sessionDate =
    document.getElementById("sessionDate");


// ========================================
// GET SELECTED STUDENT AND SKILL
// FROM MATCH PAGE
// ========================================

const savedStudent =
    localStorage.getItem("selectedStudent");

const savedSkill =
    localStorage.getItem("selectedSkill");


// Automatically select student

if (savedStudent) {

    document.getElementById("student").value =
        savedStudent;

}


// Automatically select skill

if (savedSkill) {

    document.getElementById("skill").value =
        savedSkill;

}


// ========================================
// PREVENT SELECTING PAST DATES
// ========================================

const today =
    new Date().toISOString().split("T")[0];

sessionDate.min = today;


// ========================================
// SEND SESSION REQUEST
// ========================================

sessionForm.addEventListener(
    "submit",
    function (event) {

        // Stop page from refreshing

        event.preventDefault();


        // Get form values

        const student =
            document.getElementById("student").value;

        const skill =
            document.getElementById("skill").value;

        const date =
            document.getElementById("sessionDate").value;

        const time =
            document.getElementById("sessionTime").value;

        const message =
            document.getElementById("sessionMessage").value.trim();


        // ========================================
        // CHECK ALL FIELDS
        // ========================================

        if (
            student === "" ||
            skill === "" ||
            date === "" ||
            time === "" ||
            message === ""
        ) {

            alert(
                "⚠️ Please fill all the fields."
            );

            return;

        }


        // ========================================
        // SUCCESS MESSAGE
        // ========================================

        alert(
            "✅ Session request sent!\n\n" +

            "Student: " +
            student +

            "\nSkill: " +
            skill +

            "\nDate: " +
            date +

            "\nTime: " +
            time
        );


        // ========================================
        // CLEAR SAVED DATA
        // ========================================

        localStorage.removeItem(
            "selectedStudent"
        );

        localStorage.removeItem(
            "selectedSkill"
        );


        // Clear form

        sessionForm.reset();

    }
);