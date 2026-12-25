package com.github.ronyx2.omkamera;

import java.util.Map;

public final class AlphaSprint10Test {
    private static void check(boolean condition) {
        if (!condition) {
            throw new AssertionError("Capability evidence");
        }
    }

    public static void main(String[] args) {
        AlphaSessionCapabilities capabilities = new AlphaSessionCapabilities();
        Object first = new Object();
        Object second = new Object();
        AlphaSessionCapabilities.Feature faces = AlphaSessionCapabilities.Feature.FACES;
        AlphaSessionCapabilities.Observation registered = AlphaSessionCapabilities.Observation.REGISTERED;
        AlphaSessionCapabilities.Observation observed = AlphaSessionCapabilities.Observation.OBSERVED;
        AlphaSessionCapabilities.Observation unseen = AlphaSessionCapabilities.Observation.UNSEEN;

        capabilities.open(first);
        capabilities.record(second, faces, observed);
        check(capabilities.snapshot().get(faces) == unseen);
        capabilities.record(first, faces, registered);
        Map<AlphaSessionCapabilities.Feature, AlphaSessionCapabilities.Observation> before =
                capabilities.snapshot();
        capabilities.record(first, faces, observed);
        capabilities.record(first, faces, registered);
        check(before.get(faces) == registered);
        check(capabilities.snapshot().get(faces) == observed);
        check(capabilities.snapshot().get(AlphaSessionCapabilities.Feature.RAW_FILTER) == unseen);

        capabilities.close();
        capabilities.record(first, faces, observed);
        check(capabilities.snapshot().get(faces) == unseen);
        capabilities.open(second);
        capabilities.record(first, faces, observed);
        check(capabilities.snapshot().get(faces) == unseen);
        check(AlphaSessionCapabilities.declarations(AlphaSprint10Test.class.getClassLoader()).get(faces)
                .equals("class missing"));

        System.out.println("Sprint 10 capability declarations and session provenance passed");
    }
}
