// Отримуємо область для побудови діаграми
const canvas = document.getElementById("comparisonChart");

// Підключаємо відображення числових значень
Chart.register(ChartDataLabels);

// Створюємо діаграму порівняння
const comparisonChart = new Chart(canvas, {

    type: "bar", // Встановлюємо стовпчиковий тип діаграми

    data: {

        // Назви статистичних показників
        labels: [
            "Очки",
            "Підбирання",
            "Передачі",
            "Ефективність"
        ],

        datasets: [

            {
                label: "А", // Позначення першого гравця

                data: [
                    playerA.points, // Очки першого гравця
                    playerA.rebounds, // Підбирання першого гравця
                    playerA.assists, // Передачі першого гравця
                    playerA.efficiency // Ефективність першого гравця
                ],

                backgroundColor: "#e98019", // Помаранчевий колір

                barThickness: 24 // Товщина стовпців
            },

            {
                label: "Б", // Позначення другого гравця

                data: [
                    playerB.points, // Очки другого гравця
                    playerB.rebounds, // Підбирання другого гравця
                    playerB.assists, // Передачі другого гравця
                    playerB.efficiency // Ефективність другого гравця
                ],

                backgroundColor: "#21194f", // Фіолетовий колір

                barThickness: 24 // Товщина стовпців
            }

        ]

    },

    options: {

        indexAxis: "y", // Робимо діаграму горизонтальною

        responsive: true, // Адаптуємо до розміру екрана

        maintainAspectRatio: false, // Дозволяємо змінювати висоту

        layout: {

            padding: {

                right: 45 // Залишаємо місце для чисел

            }

        },

        scales: {

            x: {

                beginAtZero: true, // Починаємо шкалу від нуля

                display: false, // Приховуємо горизонтальну вісь

                grace: "10%" // Додаємо вільне місце після стовпців

            },

            y: {

                grid: {

                    display: false // Прибираємо лінії сітки

                },

                border: {

                    display: false // Прибираємо рамку осі

                },

                ticks: {

                    color: "#666666", // Колір підписів

                    font: {

                        size: 14 // Розмір підписів

                    }

                }

            }

        },

        plugins: {

            legend: {

                position: "top", // Розташовуємо легенду зверху

                align: "end", // Вирівнюємо легенду праворуч

                labels: {

                    boxWidth: 15, // Ширина кольорового квадрата

                    boxHeight: 15 // Висота кольорового квадрата

                }

            },

            datalabels: {

                anchor: "end", // Розташовуємо число в кінці стовпця

                align: "end", // Виводимо число після стовпця

                color: "#333333", // Колір числових значень

                formatter: function(value) {

                    // Приховуємо відсутні значення
                    return value === null ? "" : value;

                },

                font: {

                    size: 13 // Розмір числових значень

                }

            }

        }

    }

});