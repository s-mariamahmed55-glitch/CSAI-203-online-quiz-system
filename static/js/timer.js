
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
    let saveQueue = Promise.resolve();

    async function saveAnswer(questionId, optionId) {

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
            throw new Error(data.error || "Could not save answer");
        }
    }

    document.querySelectorAll(
        'input[type="radio"]'
    ).forEach(function (radio) {

        radio.addEventListener("change", function () {

            if (submitted) {
                return;
            }

            const questionId = this.dataset.questionId;
            const optionId = this.value;

            // Save answers in order so the latest choice is not overwritten.
            saveQueue = saveQueue
                .then(() => saveAnswer(questionId, optionId))
                .catch(error => {
                    alert(error.message);
                });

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
            // Wait for pending answer saves before submitting.
            await saveQueue;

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
                alert(data.error || "Submission failed");
            }

        } catch (error) {
            alert("Could not submit the quiz. Please try again.");

            submitted = false;

            if (submitButton) {
                submitButton.disabled = false;
            }
        }
    }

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

    if (submitButton) {
        submitButton.addEventListener("click", function () {

            if (confirm("Are you sure you want to submit the quiz?")) {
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
