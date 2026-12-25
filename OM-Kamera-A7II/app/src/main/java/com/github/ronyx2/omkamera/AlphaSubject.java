package com.github.ronyx2.omkamera;

/** Coordinate-independent subject ranking. */
public final class AlphaSubject {
    public static final class Eye {
        final int x, y, blinkConfidence;
        final boolean blinking;

        Eye(int x, int y, int blinkConfidence, boolean blinking) {
            this.x = x;
            this.y = y;
            this.blinkConfidence = blinkConfidence;
            this.blinking = blinking;
        }

        boolean reportedOpen() {
            return blinkConfidence >= 60 && blinkConfidence <= 100 && !blinking;
        }
    }

    public static final class Face {
        public final int id, score, l, t, r, b;
        public final boolean eyes;
        final Eye leftEye, rightEye;

        public Face(int id, int score, int l, int t, int r, int b, boolean eyes) {
            this(id, score, l, t, r, b, eyes, null, null);
        }

        Face(int id, int score, int l, int t, int r, int b, Eye leftEye, Eye rightEye) {
            this(id, score, l, t, r, b, pairWithin(l, t, r, b, leftEye, rightEye), leftEye, rightEye);
        }

        private Face(int id, int score, int l, int t, int r, int b, boolean eyes, Eye leftEye, Eye rightEye) {
            this.id = id;
            this.score = score;
            this.l = l;
            this.t = t;
            this.r = r;
            this.b = b;
            this.eyes = eyes;
            this.leftEye = leftEye;
            this.rightEye = rightEye;
        }

        private static boolean within(int l, int t, int r, int b, Eye eye) {
            return eye != null && eye.x >= l && eye.x < r && eye.y >= t && eye.y < b;
        }

        private static boolean pairWithin(int l, int t, int r, int b, Eye one, Eye two) {
            return within(l, t, r, b, one) && within(l, t, r, b, two)
                    && (one.x != two.x || one.y != two.y);
        }

        boolean valid() {
            return score > 0 && r > l && b > t;
        }

        double rank() {
            return ((double) r - l) * ((double) b - t) * Math.min(score, 100);
        }
    }

    public static Face select(Face[] faces, int previous) {
        Face best = null, old = null;
        if (faces == null) return null;
        for (Face face : faces) {
            if (face != null && face.valid()) {
                if (best == null || face.rank() > best.rank()) best = face;
                if (face.id == previous && previous >= 0 && (old == null || face.rank() > old.rank())) old = face;
            }
        }
        Face chosen = old != null && old.rank() >= best.rank() * 0.75 ? old : best;
        if (chosen != null && chosen.id >= 0) {
            int matches = 0;
            for (Face face : faces) {
                if (face != null && face.valid() && face.id == chosen.id) matches++;
            }
            if (matches > 1) {
                return new Face(-1, chosen.score, chosen.l, chosen.t, chosen.r, chosen.b, chosen.eyes);
            }
        }
        return chosen;
    }

    public static boolean fresh(long now, long then) {
        return then >= 0 && now >= then && now - then <= 750;
    }
}
