// ===============================
// エフェクト
// ===============================

// 画面を揺らす
function shake() {
    document.body.classList.add("shake");

    setTimeout(() => {
        document.body.classList.remove("shake");
    }, 500);
}

// 紙吹雪
function celebrate() {
    confetti({
        particleCount: 120,
        spread: 80,
        origin: { x: 0.2, y: 0.6 }
    });

    confetti({
        particleCount: 120,
        spread: 80,
        origin: { x: 0.8, y: 0.6 }
    });

    setTimeout(() => {
        confetti({
            particleCount: 180,
            spread: 150,
            origin: { y: 0.5 }
        });
    }, 500);
}