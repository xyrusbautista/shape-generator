import os
import math
from datetime import datetime
from config import EXPORT_DIR


class PatternRenderer:

    def __init__(self, canvas_obj, bg_color="#0b1220"):
        self.canvas = canvas_obj
        self.bg_color = bg_color
        self.segments_3d = []
        self.building_3d = []
        self.sim_segments_3d = []
        self.flaw_markers_3d = []
        self.projected_2d = []
        self.last_color = "#22d3ee"
        self.last_pattern = ""
        self.last_intent = ""
        self.last_params = {}
        self.show_alignment_grid = False
        self.show_building_context = True
        self.simulation_active = False
        self.yaw = 0.52
        self.pitch = -0.38
        self.zoom = 1.0

    def clear(self):
        self.canvas.delete("all")
        self.segments_3d.clear()
        self.building_3d.clear()
        self.sim_segments_3d.clear()
        self.flaw_markers_3d.clear()
        self.projected_2d.clear()
        self.simulation_active = False

    def reset_camera(self, flat=False):
        self.yaw = 0.0 if flat else 0.52
        self.pitch = -1.48 if flat else -0.38
        self.zoom = 1.0
        self.render_frame()

    def orbit(self, delta_yaw, delta_pitch):
        self.yaw += delta_yaw
        self.pitch = max(
            -math.pi / 2 + 0.05,
            min(math.pi / 2 - 0.05, self.pitch + delta_pitch)
        )
        self.render_frame()

    def adjust_zoom(self, factor):
        self.zoom = max(0.35, min(3.0, self.zoom * factor))
        self.render_frame()

    def draw(self, pattern, params, color, design_intent=""):

        defaults = {
            "iterations": 16,
            "angle": 60,
            "size": 100,
            "step": 2,
            "layers": 2,
            "sides": 6
        }

        params = {
            key: params.get(key, value)
            for key, value in defaults.items()
        }

        try:
            params = {
                key: float(value)
                for key, value in params.items()
            }

            params["iterations"] = max(1, int(params["iterations"]))
            params["layers"] = max(1, int(params["layers"]))
            params["sides"] = max(3, int(params["sides"]))
            params["step"] = max(1, int(params["step"]))

        except (TypeError, ValueError):
            raise ValueError("Invalid design parameters.")

        self.last_color = color
        self.last_pattern = pattern
        self.last_intent = str(design_intent).lower()
        self.last_params = params.copy()
        self.simulation_active = False
        self.sim_segments_3d.clear()
        self.flaw_markers_3d.clear()

        iters = params["iterations"]
        angle = params["angle"]
        size = params["size"]
        step = params["step"]
        layers = params["layers"]
        sides = params["sides"]

        generators = {
            "Geodesic Dome Truss":
                lambda: self._gen_geodesic_dome_3d(
                    iters, size, angle, layers
                ),

            "Diagrid Structural Facade":
                lambda: self._gen_diagrid_facade_3d(
                    iters, size, angle, layers
                ),

            "Space-Frame Roof Truss":
                lambda: self._gen_space_frame_3d(
                    size, angle, sides, layers
                ),

            "Islamic Mashrabiya Screen":
                lambda: self._gen_mashrabiya_3d(
                    iters, size, angle, sides, layers
                ),

            "Modular Coffered Ceiling":
                lambda: self._gen_coffered_ceiling_3d(
                    size, angle, sides, layers
                ),

            "Arched Barrel Vault Truss":
                lambda: self._gen_barrel_vault_3d(
                    iters, size, angle, layers
                ),

            "Hyperbolic Paraboloid Shell":
                lambda: self._gen_hypar_shell_3d(
                    iters, size, angle, step
                ),

            "Cantilevered Pergola Canopy":
                lambda: self._gen_cantilever_canopy_3d(
                    iters, size, angle, layers
                )
        }

        if pattern not in generators:
            raise ValueError(
                f"Unknown architectural pattern: {pattern}"
            )

        raw_pattern, raw_building = generators[pattern]()

        self.segments_3d, self.building_3d = (
            self._normalize_combined_3d(
                raw_pattern, raw_building
            )
        )

        self.render_frame()

    def inspect_buildability_and_load(self, load_kn):

        if not self.segments_3d:
            return {}

        try:
            load_kn = max(1.0, float(load_kn))
        except (TypeError, ValueError):
            raise ValueError("Load must be a valid number.")

        self.flaw_markers_3d.clear()
        flaws = []

        layers = self.last_params.get("layers", 1)
        iters = self.last_params.get("iterations", 16)
        sides = self.last_params.get("sides", 6)
        angle = self.last_params.get("angle", 60)

        if layers == 1 and self.last_pattern in [
            "Space-Frame Roof Truss",
            "Cantilevered Pergola Canopy",
            "Modular Coffered Ceiling"
        ]:
            flaws.append("SINGLE-LAYER DEPTH: Limited structural depth.")
            self.flaw_markers_3d.append(
                (0, 40, 0, "THIN SPAN")
            )

        if self.last_pattern in [
            "Cantilevered Pergola Canopy",
            "Islamic Mashrabiya Screen"
        ] and sides == 4:
            flaws.append(
                "RECTANGULAR GRID: Additional diagonal bracing needed."
            )
            self.flaw_markers_3d.append(
                (120, 30, 120, "BRACING CHECK")
            )

        if iters > 38:
            flaws.append("HIGH MEMBER COUNT: Joint congestion may occur.")
            self.flaw_markers_3d.append(
                (0, 75, 0, "JOINT CHECK")
            )

        if self.last_pattern == "Cantilevered Pergola Canopy" and angle > 105:
            flaws.append(
                "CANTILEVER GEOMETRY: High overturning moment at wall anchor."
            )
            self.flaw_markers_3d.append(
                (0, 55, 165, "STABILITY CHECK")
            )

        if self.last_pattern == "Hyperbolic Paraboloid Shell" and angle > 115:
            flaws.append(
                "SHELL CURVATURE: Extreme saddle warp requires edge stiffening."
            )
            self.flaw_markers_3d.append(
                (130, 75, 0, "SHELL CHECK")
            )

        rigidity_map = {
            "Geodesic Dome Truss": 1.48,
            "Space-Frame Roof Truss": 1.42,
            "Diagrid Structural Facade": 1.35,
            "Arched Barrel Vault Truss": 1.30,
            "Modular Coffered Ceiling": 1.22,
            "Hyperbolic Paraboloid Shell": 1.15,
            "Islamic Mashrabiya Screen": 0.95,
            "Cantilevered Pergola Canopy": 0.72
        }

        typology = rigidity_map.get(self.last_pattern, 1.0)

        lengths = [
            math.sqrt(
                (x2 - x1) ** 2 +
                (y2 - y1) ** 2 +
                (z2 - z1) ** 2
            )
            for x1, y1, z1, x2, y2, z2 in self.segments_3d
        ]

        avg_len = sum(lengths) / max(1, len(lengths))
        max_len = max(lengths, default=1.0)

        redundancy = min(
            1.55, 0.78 + iters / 50 + layers * 0.18
        )

        slenderness = max(
            0.55, 135 / max(55, avg_len)
        )

        flaw_penalty = max(
            0.45, 1 - 0.22 * len(flaws)
        )

        capacity = (
            650.0 * typology *
            redundancy * slenderness * flaw_penalty
        )

        fos = capacity / max(50.0, load_kn)

        deflection = round(
            (load_kn / max(100.0, capacity)) * 38.0, 1
        )

        self.sim_segments_3d.clear()

        sag = min(
            56.0,
            (1 / max(0.28, fos)) * 18.0
        )

        for segment, seg_len in zip(
            self.segments_3d, lengths
        ):

            x1, y1, z1, x2, y2, z2 = segment

            c1 = max(
                0, 1 - min(
                    1, math.sqrt(x1 * x1 + z1 * z1) / 210
                )
            )

            c2 = max(
                0, 1 - min(
                    1, math.sqrt(x2 * x2 + z2 * z2) / 210
                )
            )

            if self.last_pattern == "Cantilevered Pergola Canopy":
                c1 = min(1, max(0, (z1 + 140) / 320))
                c2 = min(1, max(0, (z2 + 140) / 320))

            dy1 = -sag * (c1 ** 1.4)
            dy2 = -sag * (c2 ** 1.4)

            concentration = 0.65 + 0.55 * (
                (c1 + c2) / 2
            )

            slender_ratio = seg_len / max(1, max_len)

            stress = (
                (1.15 / max(0.25, fos)) *
                concentration *
                (0.7 + 0.4 * slender_ratio)
            )

            if flaws:
                stress *= 1.18

            self.sim_segments_3d.append((
                x1, y1 + dy1, z1,
                x2, y2 + dy2, z2,
                stress
            ))

        self.simulation_active = True
        self.render_frame()

        if fos >= 1.50 and not flaws:
            verdict = "LOW ESTIMATED RISK"
            status = "SAFE"
            summary = "Estimated load transfers through the modeled supports."

        elif fos >= 1.10 and len(flaws) <= 1:
            verdict = "MODERATE ESTIMATED RISK"
            status = "WARN"
            summary = (
                flaws[0] if flaws
                else "Estimated capacity margin is limited."
            )

        else:
            verdict = "HIGH ESTIMATED RISK"
            status = "UNSAFE"
            summary = (
                flaws[0] if flaws
                else "Estimated capacity margin is insufficient."
            )

        return {
            "verdict": verdict,
            "status_level": status,
            "fos": round(fos, 2),
            "capacity_kn": int(capacity),
            "applied_kn": int(load_kn),
            "deflection_mm": deflection,
            "flaws": flaws,
            "summary": summary,
            "disclaimer": (
                "Educational estimate only. "
                "Not certified structural engineering analysis."
            )
        }

    def _normalize_combined_3d(
        self, primary_segs, building_segs
    ):

        all_segs = primary_segs + building_segs

        if not all_segs:
            return [], []

        xs = [v for s in all_segs for v in (s[0], s[3])]
        ys = [v for s in all_segs for v in (s[1], s[4])]
        zs = [v for s in all_segs for v in (s[2], s[5])]

        cx = (min(xs) + max(xs)) / 2
        cy = (min(ys) + max(ys)) / 2
        cz = (min(zs) + max(zs)) / 2

        span = max(
            1.0,
            max(xs) - min(xs),
            max(ys) - min(ys),
            max(zs) - min(zs)
        )

        scale = 430.0 / span

        def transform(segs):
            return [
                (
                    (x1 - cx) * scale,
                    (y1 - cy) * scale,
                    (z1 - cz) * scale,
                    (x2 - cx) * scale,
                    (y2 - cy) * scale,
                    (z2 - cz) * scale
                )
                for x1, y1, z1, x2, y2, z2 in segs
            ]

        return transform(primary_segs), transform(building_segs)

    def _project_point(self, x, y, z, width, height):

        cy = math.cos(self.yaw)
        sy = math.sin(self.yaw)

        x1 = x * cy + z * sy
        z1 = -x * sy + z * cy

        cx = math.cos(self.pitch)
        sx = math.sin(self.pitch)

        y2 = y * cx - z1 * sx
        z2 = y * sx + z1 * cx

        depth = max(120, 650 + z2)
        factor = (750 / depth) * self.zoom

        return (
            width / 2 + x1 * factor,
            height / 2 - y2 * factor,
            z2
        )

    def _draw_architectural_datum_grid(self, w, h):
        return

    def render_frame(self):

        self.canvas.delete("all")
        self.projected_2d.clear()

        w = max(400, self.canvas.winfo_width())
        h = max(400, self.canvas.winfo_height())

        if self.show_building_context:

            for x1, y1, z1, x2, y2, z2 in self.building_3d:

                p1 = self._project_point(x1, y1, z1, w, h)
                p2 = self._project_point(x2, y2, z2, w, h)

                color = "#475569"

                self.canvas.create_line(
                    p1[0], p1[1],
                    p2[0], p2[1],
                    fill=color, width=1.1
                )

                self.projected_2d.append((
                    p1[0] - w / 2,
                    -(p1[1] - h / 2),
                    p2[0] - w / 2,
                    -(p2[1] - h / 2),
                    color
                ))

        if not self.segments_3d:
            return

        if self.simulation_active and self.sim_segments_3d:

            for x1, y1, z1, x2, y2, z2, stress in self.sim_segments_3d:

                p1 = self._project_point(x1, y1, z1, w, h)
                p2 = self._project_point(x2, y2, z2, w, h)

                if stress < 0.72:
                    color = "#a6e3a1"
                elif stress < 0.98:
                    color = "#f9e2af"
                else:
                    color = "#f38ba8"

                self.canvas.create_line(
                    p1[0], p1[1],
                    p2[0], p2[1],
                    fill=color, width=2
                )

                self.projected_2d.append((
                    p1[0] - w / 2,
                    -(p1[1] - h / 2),
                    p2[0] - w / 2,
                    -(p2[1] - h / 2),
                    color
                ))

            for fx, fy, fz, label in self.flaw_markers_3d:

                hx, hy, _ = self._project_point(
                    fx, fy, fz, w, h
                )

                self.canvas.create_oval(
                    hx - 10, hy - 10,
                    hx + 10, hy + 10,
                    outline="#f38ba8", width=2
                )

                self.canvas.create_text(
                    hx, hy - 18,
                    text=f"! {label}",
                    fill="#f38ba8",
                    font=("Consolas", 8, "bold")
                )

        else:

            for x1, y1, z1, x2, y2, z2 in self.segments_3d:

                p1 = self._project_point(x1, y1, z1, w, h)
                p2 = self._project_point(x2, y2, z2, w, h)

                avg_z = (p1[2] + p2[2]) / 2

                line_width = (
                    2.1 if avg_z < -40
                    else 1.5 if avg_z < 60
                    else 1.0
                )

                self.canvas.create_line(
                    p1[0], p1[1],
                    p2[0], p2[1],
                    fill=self.last_color,
                    width=line_width
                )

                self.projected_2d.append((
                    p1[0] - w / 2,
                    -(p1[1] - h / 2),
                    p2[0] - w / 2,
                    -(p2[1] - h / 2),
                    self.last_color
                ))

    def _build_box_room_with_windows(
        self, half_w, half_d, y_floor,
        y_ceil, win_bays=3
    ):

        b = []

        corners = [
            (-half_w, -half_d),
            (half_w, -half_d),
            (half_w, half_d),
            (-half_w, half_d)
        ]

        for i in range(4):

            x1, z1 = corners[i]
            x2, z2 = corners[(i + 1) % 4]

            b.append((x1, y_floor, z1, x2, y_floor, z2))
            b.append((x1, y_ceil, z1, x2, y_ceil, z2))
            b.append((x1, y_floor, z1, x1, y_ceil, z1))

        for i in range(1, 4):

            t = i / 4

            b.append((
                -half_w, y_floor, -half_d + 2 * half_d * t,
                half_w, y_floor, -half_d + 2 * half_d * t
            ))

        sill = y_floor + (y_ceil - y_floor) * 0.24
        head = y_floor + (y_ceil - y_floor) * 0.84

        for i in range(4):

            x1, z1 = corners[i]
            x2, z2 = corners[(i + 1) % 4]

            b.append((x1, sill, z1, x2, sill, z2))
            b.append((x1, head, z1, x2, head, z2))

            for m in range(1, win_bays * 2):

                t = m / (win_bays * 2)

                mx = x1 + (x2 - x1) * t
                mz = z1 + (z2 - z1) * t

                b.append((mx, sill, mz, mx, head, mz))

        return b

    def _build_circular_rotunda_base(
        self, radius, y_base, y_floor, nodes
    ):

        b = []

        nodes = max(4, nodes)

        corners = [
            (-radius, -radius),
            (radius, -radius),
            (radius, radius),
            (-radius, radius)
        ]

        top = []
        bottom = []
        sill = []
        head = []

        sill_y = y_floor + (y_base - y_floor) * 0.25
        head_y = y_floor + (y_base - y_floor) * 0.85

        for i in range(nodes):

            position = i / nodes * 4
            index = int(position)
            fraction = position - index

            x1, z1 = corners[index]
            x2, z2 = corners[(index + 1) % 4]

            x = x1 + (x2 - x1) * fraction
            z = z1 + (z2 - z1) * fraction

            top.append((x, y_base, z))
            bottom.append((x, y_floor, z))
            sill.append((x, sill_y, z))
            head.append((x, head_y, z))

        for i in range(nodes):

            nxt = (i + 1) % nodes

            b.append((*top[i], *top[nxt]))
            b.append((*bottom[i], *bottom[nxt]))
            b.append((*sill[i], *sill[nxt]))
            b.append((*head[i], *head[nxt]))
            b.append((*bottom[i], *top[i]))

        return b

    def _gen_geodesic_dome_3d(
        self, iters, r, angle, layers
    ):

        segs = []

        grid = max(6, min(16, iters))
        height = r * (0.75 + layers * 0.15)

        if "planetarium" in self.last_intent:
            height *= 1.3
        elif "glamping" in self.last_intent:
            height *= 0.75

        nodes = {}

        for ix in range(grid + 1):
            x = -r + 2 * r * ix / grid

            for iz in range(grid + 1):
                z = -r + 2 * r * iz / grid

                distance = (x * x + z * z) / (r * r)

                if distance <= 1:
                    y = height * math.sqrt(1 - distance)
                    nodes[(ix, iz)] = (x, y, z)

        for (ix, iz), point in nodes.items():

            for neighbor in [
                (ix + 1, iz),
                (ix, iz + 1),
                (ix + 1, iz + 1)
            ]:

                if neighbor in nodes:
                    segs.append((
                        *point, *nodes[neighbor]
                    ))

        base = []
        for i in range(grid + 1):
            for key in [
                (i, 0),
                (i, grid),
                (0, i),
                (grid, i)
            ]:
                if key in nodes:
                    base.append(nodes[key])

        bldg = []

        for i in range(len(base) - 1):
            p1 = base[i]
            p2 = base[i + 1]

            bldg.append((
                p1[0], -r * 0.55, p1[2],
                p2[0], -r * 0.55, p2[2]
            ))

        return segs, bldg

    def _gen_diagrid_facade_3d(
        self, iters, r, angle, layers
    ):

        segs = []
        bldg = []

        cols = max(8, min(20, iters))
        stories = max(6, layers * 3 + 3)
        height = r * 2.5

        rings = []

        for s in range(stories + 1):

            t = s / stories
            y = -height / 2 + t * height

            if "tapered" in self.last_intent:
                width = r * (1.25 - 0.55 * t)
            elif "seismic" in self.last_intent:
                width = r * (1.2 - 0.35 * t)
            else:
                width = r

            pts = []

            for c in range(cols + 1):
                x = -width + 2 * width * c / cols
                z = r * (1 - 0.15 * t)

                pts.append((x, y, z))

            rings.append(pts)

            for c in range(cols):
                segs.append((*pts[c], *pts[c + 1]))

        for s in range(stories):

            for c in range(cols + 1):

                segs.append((
                    *rings[s][c],
                    *rings[s + 1][c]
                ))

                if c < cols:
                    segs.append((
                        *rings[s][c],
                        *rings[s + 1][c + 1]
                    ))

        bldg = self._build_box_room_with_windows(
            r * 1.15, r * 0.75,
            -height / 2 - 22, height / 2,
            win_bays=4
        )

        return segs, bldg

    def _gen_space_frame_3d(
        self, r, angle, sides, layers
    ):

        segs = []

        grid = max(5, min(9, sides + 2))
        span = r * 2
        step = span / grid
        depth = 24 + layers * 12

        def roof_y(x, z):

            nx = x / r
            nz = z / r

            if "stadium" in self.last_intent:
                return r * 0.25 * (
                    nx * nx + nz * nz
                )

            if "convention" in self.last_intent:
                return r * 0.35 * (1 - nx * nx)

            if "airport" in self.last_intent:
                return r * 0.25 * (
                    1 - abs(nx)
                )

            return r * 0.20 * (
                1 - abs(nx * nz)
            )

        top = {}

        for gx in range(grid + 1):
            for gz in range(grid + 1):

                x = -r + gx * step
                z = -r + gz * step

                top[(gx, gz)] = (
                    x,
                    roof_y(x, z) + depth / 2,
                    z
                )

        for gx in range(grid + 1):
            for gz in range(grid):

                segs.append((
                    *top[(gx, gz)],
                    *top[(gx, gz + 1)]
                ))

        for gz in range(grid + 1):
            for gx in range(grid):

                segs.append((
                    *top[(gx, gz)],
                    *top[(gx + 1, gz)]
                ))

        bottom = {}

        for gx in range(grid):
            for gz in range(grid):

                bx = -r + (gx + 0.5) * step
                bz = -r + (gz + 0.5) * step

                by = roof_y(bx, bz) - depth / 2

                bottom[(gx, gz)] = (bx, by, bz)

                for dx in (0, 1):
                    for dz in (0, 1):

                        segs.append((
                            bx, by, bz,
                            *top[(gx + dx, gz + dz)]
                        ))

        y_floor = -r
        y_ceil = -depth / 2

        bldg = self._build_box_room_with_windows(
            r, r, y_floor, y_ceil, 4
        )

        return segs, bldg

    def _gen_mashrabiya_3d(
        self, iters, r, angle, sides, layers
    ):

        segs = []

        cols = max(4, min(7, iters // 4))
        rows = max(3, min(5, layers + 2))

        panel_w = r * 1.92
        panel_h = r * 1.62

        cell_w = panel_w / cols
        cell_h = panel_h / rows

        depth = 14
        z_front = r * 0.96

        y_bottom = -panel_h / 2
        x_left = -panel_w / 2

        for row in range(rows + 1):

            y = y_bottom + row * cell_h

            for col in range(cols):

                x1 = x_left + col * cell_w
                x2 = x1 + cell_w

                segs.append((
                    x1, y, z_front + depth / 2,
                    x2, y, z_front + depth / 2
                ))

        for col in range(cols + 1):

            x = x_left + col * cell_w

            segs.append((
                x, y_bottom, z_front,
                x, y_bottom + panel_h, z_front
            ))

        for row in range(rows):
            for col in range(cols):

                cx = x_left + (col + 0.5) * cell_w
                cy = y_bottom + (row + 0.5) * cell_h

                rx = cell_w * 0.45
                ry = cell_h * 0.45

                segs.append((
                    cx - rx, cy - ry, z_front,
                    cx + rx, cy + ry, z_front
                ))

                segs.append((
                    cx - rx, cy + ry, z_front,
                    cx + rx, cy - ry, z_front
                ))

                points = [
                    (cx, cy - ry, z_front),
                    (cx + rx, cy, z_front),
                    (cx, cy + ry, z_front),
                    (cx - rx, cy, z_front)
                ]

                for i in range(4):
                    segs.append((
                        *points[i],
                        *points[(i + 1) % 4]
                    ))

        y_floor = -r * 0.88
        y_ceil = r * 0.88

        bldg = self._build_box_room_with_windows(
            r, r * 0.85,
            y_floor, y_ceil,
            win_bays=cols
        )

        return segs, bldg

    def _gen_coffered_ceiling_3d(
        self, r, angle, sides, layers
    ):

        segs = []

        grid = max(3, min(6, sides))
        cell = r * 2 / grid
        recess = 22 + layers * 10

        for gx in range(grid):
            for gz in range(grid):

                cx = -r + (gx + 0.5) * cell
                cz = -r + (gz + 0.5) * cell

                distance = (
                    abs(cx / r) + abs(cz / r)
                )

                base = r * 0.55 + (
                    r * 0.25 * max(0, 1 - distance / 2)
                )

                outer = [
                    (cx - cell * 0.46, base, cz - cell * 0.46),
                    (cx + cell * 0.46, base, cz - cell * 0.46),
                    (cx + cell * 0.46, base, cz + cell * 0.46),
                    (cx - cell * 0.46, base, cz + cell * 0.46)
                ]

                inner = [
                    (cx - cell * 0.22, base + recess, cz - cell * 0.22),
                    (cx + cell * 0.22, base + recess, cz - cell * 0.22),
                    (cx + cell * 0.22, base + recess, cz + cell * 0.22),
                    (cx - cell * 0.22, base + recess, cz + cell * 0.22)
                ]

                for k in range(4):

                    segs.append((
                        *outer[k], *outer[(k + 1) % 4]
                    ))

                    segs.append((
                        *inner[k], *inner[(k + 1) % 4]
                    ))

                    segs.append((
                        *outer[k], *inner[k]
                    ))

        y_ceil = r * 0.55
        y_floor = -r * 0.75

        bldg = self._build_box_room_with_windows(
            r, r, y_floor, y_ceil, 3
        )

        return segs, bldg

    def _gen_barrel_vault_3d(
        self, iters, r, angle, layers
    ):

        segs = []

        arches = max(5, min(11, iters // 2))
        arch_segments = 14

        length = r * 1.8
        thickness = 16 + layers * 8

        if "hangar" in self.last_intent:
            rise = 1.25
        elif "market" in self.last_intent:
            rise = 0.72
        else:
            rise = 0.95

        rings = []

        for a in range(arches):

            z = -length / 2 + length * a / max(
                1, arches - 1
            )

            outer = []

            for s in range(arch_segments + 1):

                x = -r + 2 * r * s / arch_segments

                y = rise * math.sqrt(
                    max(0, r * r - x * x)
                )

                outer.append((x, y, z))

            rings.append(outer)

            for s in range(arch_segments):

                segs.append((
                    *outer[s], *outer[s + 1]
                ))

                inner_x1 = outer[s][0] * (
                    (r - thickness) / r
                )

                inner_x2 = outer[s + 1][0] * (
                    (r - thickness) / r
                )

                inner_y1 = rise * math.sqrt(
                    max(0, (r - thickness) ** 2 - inner_x1 ** 2)
                )

                inner_y2 = rise * math.sqrt(
                    max(0, (r - thickness) ** 2 - inner_x2 ** 2)
                )

                segs.append((
                    inner_x1, inner_y1, z,
                    inner_x2, inner_y2, z
                ))

        for a in range(arches - 1):

            for s in range(arch_segments + 1):

                segs.append((
                    *rings[a][s],
                    *rings[a + 1][s]
                ))

        bldg = self._build_box_room_with_windows(
            r, length / 2,
            -r * 0.72, 0,
            4
        )

        return segs, bldg

    def _gen_hypar_shell_3d(
        self, iters, r, angle, step
    ):

        segs = []

        grid = max(8, min(16, iters // 2))
        elevation = r * 0.58

        if "amphitheater" in self.last_intent:
            warp = r * 0.78
        elif "beach" in self.last_intent:
            warp = r * 0.42
        else:
            warp = r * 0.60

        nodes = {}

        for ix in range(grid + 1):

            u = -1 + 2 * ix / grid

            for iz in range(grid + 1):

                v = -1 + 2 * iz / grid

                x = u * r
                z = v * r

                y = elevation + warp * u * v

                nodes[(ix, iz)] = (x, y, z)

        for ix in range(grid + 1):

            for iz in range(grid):

                segs.append((
                    *nodes[(ix, iz)],
                    *nodes[(ix, iz + 1)]
                ))

        for iz in range(grid + 1):

            for ix in range(grid):

                segs.append((
                    *nodes[(ix, iz)],
                    *nodes[(ix + 1, iz)]
                ))

        if step % 2 == 0:

            for ix in range(grid):
                for iz in range(grid):

                    segs.append((
                        *nodes[(ix, iz)],
                        *nodes[(ix + 1, iz + 1)]
                    ))

        y_floor = -r * 0.65
        bldg = []

        for ix, iz in [
            (0, 0),
            (grid, 0),
            (grid, grid),
            (0, grid)
        ]:

            px, py, pz = nodes[(ix, iz)]

            bldg.append((
                px, y_floor, pz,
                px, py, pz
            ))

        bldg.extend(
            self._build_box_room_with_windows(
                r * 0.82,
                r * 0.82,
                y_floor,
                elevation - warp * 0.35,
                3
            )
        )

        return segs, bldg

    def _gen_cantilever_canopy_3d(
        self, iters, r, angle, layers
    ):

        segs = []

        ribs = 7
        y_mount = r * 0.35

        is_stadium = (
            "stadium" in self.last_intent
            or "grandstand" in self.last_intent
        )

        is_pergola = (
            "pergola" in self.last_intent
            or "terrace" in self.last_intent
        )

        is_museum = (
            "museum" in self.last_intent
            or "drop-off" in self.last_intent
        )

        if is_stadium:
            bays = max(6, min(10, iters // 2))
            width = r * 2.3
            reach = r * 2.1
            truss_h = 34 + layers * 12
            tilt = r * 0.55

        elif is_pergola:
            bays = max(7, min(12, iters // 2))
            width = r * 2
            reach = r * 1.45
            truss_h = 12
            tilt = 0

        elif is_museum:
            bays = max(4, min(7, iters // 3))
            width = r * 1.8
            reach = r * 1.75
            truss_h = 22 + layers * 8
            tilt = r * 0.12

        else:
            bays = max(5, min(9, iters // 3))
            width = r * 2.2
            reach = r * 1.85
            truss_h = 28 + layers * 10
            tilt = r * 0.38

        rib_top = []
        rib_bottom = []

        for b in range(bays + 1):

            x = -width / 2 + width * b / bays

            top = []
            bottom = []

            for k in range(ribs + 1):

                t = k / ribs
                z = t * reach

                taper = (
                    1 - 0.15 * t
                    if is_pergola
                    else 1 - 0.72 * t
                )

                lift = y_mount + tilt * t

                top.append((
                    x, lift + truss_h * taper, z
                ))

                bottom.append((
                    x, lift, z
                ))

            rib_top.append(top)
            rib_bottom.append(bottom)

            for k in range(ribs):

                segs.append((
                    *top[k], *top[k + 1]
                ))

                segs.append((
                    *bottom[k], *bottom[k + 1]
                ))

                segs.append((
                    *top[k], *bottom[k]
                ))

            segs.append((
                *top[-1], *bottom[-1]
            ))

            if is_pergola:

                segs.append((
                    x, bottom[-1][1], bottom[-1][2],
                    x, -r * 0.65, bottom[-1][2]
                ))

            else:

                segs.append((
                    x, y_mount + truss_h + r * 0.42, 0,
                    *top[ribs // 2]
                ))

        for k in range(1, ribs + 1):

            for b in range(bays):

                segs.append((
                    *rib_top[b][k],
                    *rib_top[b + 1][k]
                ))

                if is_pergola or is_stadium:

                    segs.append((
                        *rib_bottom[b][k],
                        *rib_bottom[b + 1][k]
                    ))

        y_floor = -r * 0.65
        y_top = y_mount + truss_h + r * 0.58

        bldg = self._build_box_room_with_windows(
            r * 1.15,
            r * 0.75,
            y_floor,
            y_top,
            4
        )

        return segs, bldg

    def export_svg(self, pattern_name):

        if not self.projected_2d:
            return ""

        os.makedirs(EXPORT_DIR, exist_ok=True)

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        safe_name = "".join(
            c.lower() if c.isalnum() else "_"
            for c in pattern_name
        ).strip("_")

        filepath = os.path.join(
            EXPORT_DIR,
            f"{safe_name}_{timestamp}.svg"
        )

        lines = [
            '<svg xmlns="http://www.w3.org/2000/svg" '
            'viewBox="-400 -400 800 800">',
            f'<rect x="-400" y="-400" width="800" '
            f'height="800" fill="{self.bg_color}"/>'
        ]

        for segment in self.projected_2d:

            x1, y1, x2, y2 = segment[:4]

            color = (
                segment[4]
                if len(segment) > 4
                else self.last_color
            )

            lines.append(
                f'<line x1="{x1:.2f}" y1="{-y1:.2f}" '
                f'x2="{x2:.2f}" y2="{-y2:.2f}" '
                f'stroke="{color}" stroke-width="1.5" '
                f'fill="none"/>'
            )

        lines.append("</svg>")

        try:
            with open(
                filepath, "w", encoding="utf-8"
            ) as file:
                file.write("\n".join(lines))

        except OSError as error:
            raise OSError(
                f"Could not export SVG: {error}"
            ) from error

        return filepath