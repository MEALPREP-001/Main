const inr = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR", maximumFractionDigits: 0 });

export const rupees = (amount) => inr.format(amount);
export const plural = (n, one, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;
export const toggle = (list, item) => (list.includes(item) ? list.filter((x) => x !== item) : [...list, item]);
