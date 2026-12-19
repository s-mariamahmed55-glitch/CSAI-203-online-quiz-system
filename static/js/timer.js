function startQuizTimer(seconds, saveUrl) {
    let remaining = Math.max(0, Number(seconds));
    let interval = null;
    const timer = document.getElementById("timer");
    const form = document.getElementById("quiz-form");
    const questions = Array.from(document.querySelectorAll(".question"));
    const previous = document.getElementById("previous");
    const next = document.getElementById("next");
    let current = 0;
    let saving = Promise.resolve();
    let submitting = false;

    function showQuestion() {
        questions.forEach(function (question, index) { question.hidden = index !== current; });
        previous.hidden = current === 0;
        next.hidden = current >= questions.length - 1;
        document.getElementById("question-number").textContent = "Question " + (current + 1) + " of " + questions.length;
    }
    previous.addEventListener("click", function () { if (current > 0) current--; showQuestion(); });
    next.addEventListener("click", function () { if (current < questions.length - 1) current++; showQuestion(); });
    showQuestion();
    form.querySelectorAll('input[type="radio"]').forEach(function (input) {
        input.addEventListener("change", function () {
            const data = new URLSearchParams({question_id: input.name.slice(9), selected_option: input.value});
            saving = saving.then(function () { return fetch(saveUrl, {method: "POST", body: data}); });
        });
    });
    form.addEventListener("submit", function (event) {
        if (!submitting) {
            event.preventDefault();
            submitting = true;
            saving.finally(function () { form.submit(); });
        }
    });

    function updateTimer() {
        const minutes = Math.floor(remaining / 60);
        const seconds = remaining % 60;

        timer.textContent =
            String(minutes).padStart(2, "0") + ":" +
            String(seconds).padStart(2, "0");

        if (remaining <= 0) {
            clearInterval(interval);
            form.requestSubmit();
            return;
        }

        remaining--;
    }

    updateTimer();

    interval = setInterval(updateTimer, 1000);
}
