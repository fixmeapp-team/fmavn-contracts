import readSchemaShape from './readSchemaShape.js';

// References are resolved before the rules run; the title still tells them apart.
const MONEY_SCHEMA_TITLE = 'MoneyAmount';

export default function checkMoneyCurrency(objectSchema) {
  const { fieldMap } = readSchemaShape(objectSchema);
  const moneyFields = Object.keys(fieldMap).filter((fieldName) => fieldMap[fieldName]?.title === MONEY_SCHEMA_TITLE);

  return moneyFields.length === 0 || fieldMap.currency
    ? []
    : [{ message: `Money in ${moneyFields.join(', ')} needs a currency field next to it (section 5).` }];
}
