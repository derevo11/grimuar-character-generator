"use strict";

// Векторный портрет из portraits.py: те же координаты, цвета и детали.
(() => {
    const NS = "http://www.w3.org/2000/svg";
    const skins = {
        "Человек": "#c99876", "Эльф": "#e2c6a1", "Дварф": "#b98265",
        "Полурослик": "#d6a77f", "Орк": "#78916c"
    };
    const accents = {
        "Воин": "#a85d55", "Маг": "#8978b8", "Плут": "#6d8791",
        "Жрец": "#d8b46b", "Следопыт": "#729573", "Бард": "#b879a2"
    };

    function draw(container, race, cls) {
        const skin = skins[race];
        const accent = accents[cls];
        const svg = document.createElementNS(NS, "svg");
        svg.setAttribute("viewBox", "0 0 116 116");
        svg.setAttribute("aria-hidden", "true");
        svg.setAttribute("focusable", "false");
        svg.setAttribute("data-race", race);
        svg.setAttribute("data-class", cls);

        function shape(tag, attrs, text) {
            const node = document.createElementNS(NS, tag);
            for (const [name, value] of Object.entries(attrs)) node.setAttribute(name, value);
            if (text !== undefined) node.textContent = text;
            svg.append(node);
        }

        function oval(x1, y1, x2, y2, fill, stroke, width = 1) {
            shape("ellipse", {
                cx: (x1 + x2) / 2, cy: (y1 + y2) / 2,
                rx: (x2 - x1) / 2, ry: (y2 - y1) / 2,
                fill, stroke, "stroke-width": width
            });
        }

        function polygon(points, fill, stroke, width = 1) {
            shape("polygon", {
                points: points.join(" "), fill, stroke,
                "stroke-width": width, "stroke-linejoin": "round"
            });
        }

        function line(points, stroke, width = 1) {
            shape("polyline", {
                points: points.join(" "), fill: "none", stroke,
                "stroke-width": width, "stroke-linejoin": "round"
            });
        }

        function rectangle(x1, y1, x2, y2, fill) {
            shape("rect", { x: x1, y: y1, width: x2 - x1, height: y2 - y1, fill });
        }

        oval(5, 5, 111, 111, "#202839", "#a68b59", 2);
        oval(14, 14, 102, 102, "none", "#485166");
        polygon([21,101,28,79,44,69,72,69,88,79,95,101], accent, "#101722", 2);
        polygon([47,68,58,87,69,68], skin, "#101722");
        if (race === "Эльф" || race === "Орк") {
            polygon([42,44,22,32,32,57,43,61], skin, "#101722");
            polygon([74,44,94,32,84,57,73,61], skin, "#101722");
        } else {
            oval(32, 43, 47, 63, skin, "#101722");
            oval(69, 43, 84, 63, skin, "#101722");
        }
        polygon([37,34,46,24,70,24,79,34,77,59,68,73,48,73,39,59], skin, "#101722", 2);
        polygon([35,42,33,30,43,19,66,16,80,27,82,43,70,32,55,35,46,29], "#40323c", "#101722");
        for (const x of [48, 68]) line([x-4,47,x+4,47], "#292333", 2);
        line([58,48,55,57,60,57], "#795b50");
        line([52,63,64,63], "#563b36", 2);

        if (race === "Дварф") {
            polygon([40,56,48,60,58,65,68,60,76,56,73,75,58,88,43,75], "#67443b", "#30262c");
        }
        if (race === "Орк") {
            for (const x of [49, 67]) polygon([x-3,65,x,56,x+3,65], "#f3e4c4", "#776b55");
        }
        if (cls === "Маг") {
            polygon([29,35,48,32,65,8,79,32,91,36,83,42,34,42], accent, "#d7bd85");
        } else if (cls === "Воин") {
            polygon([34,39,34,25,46,15,70,15,82,25,82,39,70,35,58,29,46,35], "#8f9ca8", "#d4c4a4");
        } else if (cls === "Плут" || cls === "Следопыт") {
            shape("path", { d: "M 28 48 A 30 35 0 0 1 88 48", fill: "none", stroke: accent, "stroke-width": 8 });
        } else if (cls === "Жрец") {
            rectangle(53, 78, 63, 94, "#f0d99c");
            rectangle(48, 82, 68, 87, "#f0d99c");
        } else if (cls === "Бард") {
            polygon([74,27,89,10,87,30,78,38], accent, "#e5bb72");
        }
        oval(49, 91, 67, 109, "#171b26", "#e5bb72");
        shape("text", {
            x: 58, y: 100, fill: "#e5bb72", "font-family": "Segoe UI, Arial, sans-serif",
            "font-size": 12, "font-weight": "bold", "text-anchor": "middle",
            "dominant-baseline": "central"
        }, cls[0]);

        container.replaceChildren(svg);
    }

    window.GrimuarPortraits = Object.freeze({ draw });
})();
