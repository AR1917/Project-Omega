package com.github.ronyx2.omkamera;

/** Atomic face observations scoped to one listener registration. Time is host receipt time. */
final class AlphaPortraitState {
    static final class Observation {
        final AlphaSubject.Face face;
        final long time;
        final double speed;
        final int sightings;

        Observation(AlphaSubject.Face face, long time, double speed, int sightings) {
            this.face = face;
            this.time = time;
            this.speed = speed;
            this.sightings = sightings;
        }

        boolean stable() {
            return sightings >= 3;
        }
    }

    private long generation;
    private boolean active;
    private Observation current;

    synchronized long start() {
        active = true;
        current = null;
        return ++generation;
    }

    synchronized void stop() {
        active = false;
        current = null;
        ++generation;
    }

    synchronized void clear(long now) {
        if (active && (current == null || now >= current.time)) {
            current = new Observation(null, now, Double.NaN, 0);
        }
    }

    synchronized void update(long token, AlphaSubject.Face[] faces, long now) {
        if (!active || token != generation || now < 0 || (current != null && now <= current.time)) {
            return;
        }
        Observation old = current;
        boolean recent = old != null && now - old.time <= 500;
        AlphaSubject.Face previous = recent ? old.face : null;
        AlphaSubject.Face face = AlphaSubject.select(faces, previous == null ? -1 : previous.id);
        if (previous != null && face != null && face.id == previous.id && !AlphaMotion.sameTrack(previous, face)) {
            face = AlphaSubject.select(faces, -1);
        }
        boolean continuous = AlphaMotion.sameTrack(previous, face);
        int sightings = continuous ? Math.min(3, old.sightings + 1) : face == null ? 0 : 1;
        double speed = continuous ? AlphaMotion.speed(previous, old.time, face, now) : Double.NaN;
        current = new Observation(face, now, speed, sightings);
    }

    synchronized Observation get(long now) {
        return active && current != null && current.face != null && AlphaSubject.fresh(now, current.time)
                ? current : null;
    }
}
