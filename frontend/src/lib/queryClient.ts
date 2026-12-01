
import { QueryClient } from '@tanstack/react-query';
import axios from 'axios';


export const queryClient = new QueryClient({

    defaultOptions: {

        queries: {

            staleTime: 30 * 1000,

            gcTime: 5 * 60 * 1000,

            refetchOnWindowFocus: true,

            refetchOnReconnect: true,

            refetchOnMount: true,

            networkMode: 'always',

            retry: (failureCount, error) => {

                if (axios.isAxiosError(error)) {

                    const status = error.response?.status;

                    if (
                        status !== undefined &&
                        status >= 400 &&
                        status < 500
                    ) {
                        return false;
                    }
                }

                return failureCount < 2;
            },

            retryDelay: (attemptIndex) =>
                Math.min(
                    1000 * 2 ** attemptIndex,
                    10000,
                ),

        },

        mutations: {

            retry: false,

            networkMode: 'always',

        },

    },

});
