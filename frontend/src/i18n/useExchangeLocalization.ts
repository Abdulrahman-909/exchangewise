import { useLocalizedFormatting } from './useLocalizedFormatting';

import { exchangeErrorKeys } from './exchangeTransactionResources';


export function useExchangeLocalization() {

    const formatting = useLocalizedFormatting();

    const { t } = formatting;


    function errorText(message: string): string {

        if (
            Object.prototype.hasOwnProperty.call(
                exchangeErrorKeys,
                message,
            )
        ) {

            return t(exchangeErrorKeys[message], {
                defaultValue: message,
            });
        }

        return message;
    }


    return {
        ...formatting,
        errorText,
    };
}
