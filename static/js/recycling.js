
document.addEventListener("DOMContentLoaded", function () {

    const plasticInput = document.getElementById("plastic");
    const glassInput = document.getElementById("glass");
    const metalInput = document.getElementById("metal");

    const totalDisplay = document.getElementById("totalPackages");
    const depositDisplay = document.getElementById("recoveredDeposit");
    const xpDisplay = document.getElementById("earnedXP");

    const saveButton = document.getElementById("saveSessionButton");
    const form = document.getElementById("recyclingForm");
    const errorDisplay = document.getElementById("recyclingError");

    if (!form) {
        return;
    }

    const inputs = [
        plasticInput,
        glassInput,
        metalInput
    ];

    const DEPOSIT_PER_PACKAGE = 0.50;
    const XP_PER_PACKAGE = 10;
    const MAX_PACKAGES = 1000;


    // UPDATE SESSION SUMMARY

    function updateSummary() {

        const quantities = inputs.map(function (input) {
            return input.valueAsNumber;
        });

        const valid = quantities.every(function (value) {
            return Number.isInteger(value) &&
                   value >= 0 &&
                   value <= MAX_PACKAGES;
        });

        if (!valid) {

            totalDisplay.textContent = "—";
            depositDisplay.textContent = "—";
            xpDisplay.textContent = "—";

            errorDisplay.textContent =
                "Please enter valid whole numbers.";

            saveButton.disabled = true;

            return false;

        }

        const total = quantities.reduce(
            (sum, quantity) => sum + quantity, 0
        );

        const deposit = total * DEPOSIT_PER_PACKAGE;

        const xp = total * XP_PER_PACKAGE;

        totalDisplay.textContent = total;

        depositDisplay.textContent =
            deposit.toFixed(2) + " RON";

        xpDisplay.textContent = "+" + xp + " XP";

        if (total > MAX_PACKAGES) {

            errorDisplay.textContent =
                "Maximum 1000 packages per session.";

        } else {

            errorDisplay.textContent = "";

        }

        const canSave = total > 0 &&
                        total <= MAX_PACKAGES;

        saveButton.disabled = !canSave;

        return canSave;

    }


    // PLUS AND MINUS BUTTONS

    const quantityButtons =
        document.querySelectorAll(".quantity-btn");

    quantityButtons.forEach(function (button) {

        button.addEventListener("click", function () {

            const inputId = button.dataset.target;

            const step = Number(button.dataset.step);

            const input = document.getElementById(inputId);

            let currentValue = input.valueAsNumber;

            if (!Number.isInteger(currentValue)) {
                currentValue = 0;
            }

            const newValue = Math.max(
                0,
                Math.min(
                    MAX_PACKAGES,
                    currentValue + step
                )
            );

            input.value = newValue;

            updateSummary();

        });

    });


    // MANUAL INPUT CHANGES

    inputs.forEach(function (input) {

        input.addEventListener("input", updateSummary);

    });


    // PREVENT INVALID OR REPEATED SUBMISSION

    form.addEventListener("submit", function (event) {

        if (!updateSummary()) {

            event.preventDefault();

            return;

        }

        saveButton.disabled = true;

        saveButton.textContent = "Saving session...";

    });


    // INITIAL SUMMARY

    updateSummary();

});
