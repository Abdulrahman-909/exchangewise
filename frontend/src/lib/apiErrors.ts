import axios from 'axios';


export function getApiErrorMessage(
    error: unknown,
): string {

    if (axios.isAxiosError(error)) {

        const data: unknown = error.response?.data;

        if (error.response?.status === 503) {
            return 'The server is temporarily busy. Refresh and verify the operation before trying again.';
        }

        if (error.response?.status === 401 ||
            error.response?.status === 403) {
            return 'Authentication or permission denied.';
        }

        if (error.response &&
            error.response.status >= 500) {
            return 'A server error occurred. Verify the operation before trying again.';
        }

        if (typeof data === 'object' && data !== null) {

            const fields = data as Record<string, unknown>;

            if (typeof fields.detail === 'string') {
                return fields.detail;
            }

            const messages = Object.entries(fields)
                .filter(([key]) => key !== 'code')
                .flatMap(([key, value]) => {

                    if (typeof value === 'string') {
                        return [`${key}: ${value}`];
                    }

                    if (Array.isArray(value)) {
                        return value
                            .filter(
                                item => typeof item === 'string',
                            )
                            .map(
                                item => `${key}: ${item}`,
                            );
                    }

                    return [];
                });

            if (messages.length > 0) {
                return messages.join(' ');
            }
        }

        if (!error.response) {
            return 'Connection interrupted. Refresh and verify whether the operation was completed.';
        }

        return 'The server rejected the request.';
    }

    if (error instanceof Error) {
        return error.message;
    }

    return 'An unexpected error occurred.';
}
