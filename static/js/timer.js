
document.addEventListener("DOMContentLoaded", function () {

    const timer = document.getElementById("timer");
    const quizContainer = document.getElementById("quiz-container");
    const submitButton = document.getElementById("submit-button");

    if (!timer || !quizContainer) {
        return;
    }

    const attemptId = quizContainer.dataset.attemptId;

    let remainingSeconds = Number(timer.dataset.seconds);
    let submitted = false;

    function updateTimer() {

        const minutes = Math.floor(remainingSeconds / 60);
        const seconds = remainingSeconds % 60;

        timer.textContent =
            String(minutes).padStart(2, "0") + ":" +
            String(seconds).padStart(2, "0");

        if (remainingSeconds <= 0) {
            submitQuiz();
            return;
        }

        remainingSeconds--;
    }

    async function saveAnswer(questionId, optionId) {

        try {
            const response = await fetch(
                `/quiz/${attemptId}/answer`,
                {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json"
                    },
                    body: JSON.stringify({
                        question_id: questionId,
                        option_id: optionId
                    })
                }
            );

            if (!response.ok) {
                const data = await response.json();
                alert(data.error || "Could not save answer.");
            }

        } catch (error) {
            alert("Connection error. Your answer may not have been saved.");
        }
    }

    document.querySelectorAll(
        'input[type="radio"]'
    ).forEach(function (radio) {

        radio.addEventListener("change", function () {

            saveAnswer(
                this.dataset.questionId,
                this.value
            );

        });

    });

    async function submitQuiz() {

        if (submitted) {
            return;
        }

        submitted = true;

        if (submitButton) {
            submitButton.disabled = true;
        }

        try {

            const response = await fetch(
                `/quiz/${attemptId}/submit`,
                {
                    method: "POST"
                }
            );

            const data = await response.json();

            if (response.ok && data.redirect_url) {
                window.location.href = data.redirect_url;
            } else {
                submitted = false;
                alert(data.error || "Submission failed.");

                if (submitButton) {
                    submitButton.disabled = false;
                }
            }

        } catch (error) {

            submitted = false;
            alert("Connection error while submitting.");

            if (submitButton) {
                submitButton.disabled = false;
            }
        }
    }

    if (submitButton) {
        submitButton.addEventListener("click", function () {

            const confirmed = confirm(
                "Are you sure you want to submit the quiz?"
            );

            if (confirmed) {
                submitQuiz();
            }

        });
    }

    updateTimer();

    const timerInterval = setInterval(function () {

        if (submitted) {
            clearInterval(timerInterval);
            return;
        }

        updateTimer();

    }, 1000);

});
