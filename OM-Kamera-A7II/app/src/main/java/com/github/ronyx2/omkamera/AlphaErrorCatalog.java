package com.github.ronyx2.omkamera;

/**
 * Standardized schema-v1 error code catalog shared across camera HTTP endpoints (#60).
 */
public final class AlphaErrorCatalog {
    public static final String INVALID_PATH = "invalid_path";
    public static final String NOT_FOUND = "not_found";
    public static final String REMOTE_DISABLED = "remote_disabled";
    public static final String INVALID_CODE = "invalid_code";
    public static final String RATE_LIMITED = "rate_limited_or_readonly";
    public static final String HASH_FAILED = "hash_failed";
    public static final String READ_FAILED = "read_failed";
    public static final String NO_EMBEDDED_PREVIEW = "no_embedded_preview";

    private AlphaErrorCatalog() {
    }

    public static String json(String code) {
        return AlphaApiGuard.errorJson(code);
    }

    public static String recoveryAction(String code) {
        if (INVALID_PATH.equals(code) || INVALID_CODE.equals(code)) {
            return "verify_request_parameters";
        }
        if (NOT_FOUND.equals(code) || NO_EMBEDDED_PREVIEW.equals(code)) {
            return "refresh_media_index";
        }
        if (REMOTE_DISABLED.equals(code)) {
            return "enable_remote_control_in_app";
        }
        if (RATE_LIMITED.equals(code)) {
            return "retry_after_backoff";
        }
        if (HASH_FAILED.equals(code) || READ_FAILED.equals(code)) {
            return "check_sd_card_and_retry";
        }
        return "abort_and_restore_settings";
    }
}
