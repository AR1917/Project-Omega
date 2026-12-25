package com.github.ronyx2.omkamera;

public final class AlphaSprint12Test {
    private static final long START = 100;

    private static void check(boolean condition, String message) {
        if (!condition) throw new AssertionError(message);
    }

    private static AlphaSubject.Face face(int id, int x, boolean leftBlink, boolean rightBlink, int confidence) {
        return new AlphaSubject.Face(id, 90, x, 0, x + 100, 100,
                new AlphaSubject.Eye(x + 30, 40, confidence, leftBlink),
                new AlphaSubject.Eye(x + 70, 40, confidence, rightBlink));
    }

    private static void update(AlphaPortraitState state, long source, long time, AlphaSubject.Face... faces) {
        state.update(source, faces, time);
    }

    public static void main(String[] args) {
        AlphaPortraitState state = new AlphaPortraitState();
        long source = state.start();
        update(state, source, START, face(1, 0, false, false, 80));
        check(!state.get(START).stable(), "A single face report is provisional");
        check(!AlphaEyeTarget.guide(state.get(START), START).eye, "Provisional face centers the guide");
        update(state, source, 150, face(1, 5, false, false, 80));
        update(state, source, 200, face(1, 10, true, false, 80));
        AlphaEyeTarget.Guide guide = AlphaEyeTarget.guide(state.get(200), 200);
        check(state.get(200).stable() && guide.eye && guide.x > 0.5, "Stable face and alternate open eye");
        check(!AlphaEyeTarget.guide(state.get(351), 351).eye, "Old landmark falls back to face center");
        update(state, source, 250, face(1, 10, false, false, 20));
        check(!AlphaEyeTarget.guide(state.get(250), 250).eye, "Low-confidence blink information");
        update(state, source, 270, face(1, 10, true, true, 80));
        check(!AlphaEyeTarget.guide(state.get(270), 270).eye, "Both eyes report blinking");
        update(state, source, 280, new AlphaSubject.Face(1, 90, 10, 0, 110, 100,
                new AlphaSubject.Eye(-1, 20, 80, false), new AlphaSubject.Eye(50, 20, 80, false)));
        check(!AlphaEyeTarget.guide(state.get(280), 280).eye, "Out-of-face point");
        update(state, source, 285, new AlphaSubject.Face(1, 90, 10, 0, 110, 100,
                new AlphaSubject.Eye(49, 40, 80, false), new AlphaSubject.Eye(50, 40, 80, false)));
        check(!AlphaEyeTarget.guide(state.get(285), 285).eye, "Nearly coincident landmarks");
        update(state, source, 300, face(1, 400, false, false, 80));
        check(!state.get(300).stable(), "A recycled face ID resets continuity");
        update(state, source, 320, face(1, 400, false, false, 80), face(1, 405, false, false, 80));
        check(state.get(320).face.id < 0 && !state.get(320).stable(), "Duplicate IDs lose association");
        update(state, source, 330);
        check(state.get(330) == null, "Missing face clears the guide");
        update(state, source, 329, face(2, 0, false, false, 80));
        check(state.get(331) == null, "Pending older face event cannot resurrect a lost subject");
        update(state, source, 340, face(2, 0, false, false, 80));
        state.clear(350);
        update(state, source, 349, face(2, 0, false, false, 80));
        check(state.get(350) == null, "Capture clears stale portrait feedback");
        state.stop();
        long next = state.start();
        update(state, source, 400, face(1, 0, false, false, 80));
        check(state.get(400) == null, "Old listener registration");
        update(state, next, 400, face(1, 0, false, false, 80));
        check(state.get(1151) == null, "Expired face");

        AlphaAfRequest af = new AlphaAfRequest();
        Object camera = new Object();
        long request = af.begin(camera);
        long queuedFrame = af.feedbackGeneration();
        check(af.accept(request, camera) && af.currentFeedback(queuedFrame), "Native frames can follow Android completion");
        af.cancel();
        check(!af.currentFeedback(queuedFrame), "Release invalidates queued focus feedback");
        long nextRequest = af.begin(camera);
        check(!af.currentFeedback(request) && af.currentFeedback(nextRequest), "A new half press has its own generation");

        System.out.println("Sprint 12 autofocus generation, subject tracking and eye guide passed");
    }
}
