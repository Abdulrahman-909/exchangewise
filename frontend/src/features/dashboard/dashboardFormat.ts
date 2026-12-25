export function formatDashboardMoney(
    value: string,
): string {

    const [whole, fraction = '000000'] =
        value.split('.');

    return (
        whole.replace(
            /\B(?=(\d{3})+(?!\d))/g,
            ',',
        )
        + '.'
        + fraction
    );
}
