// api/jest.config.js
module.exports = {
  displayName: 'api',
  testEnvironment: '@dynatrace/js-runtime/lib/test-environment',
  transform: { '^.+\\.(ts|js)$': ['ts-jest', { tsconfig: '<rootDir>/tsconfig.json' }] },
  transformIgnorePatterns: ['/node_modules/(?!@dynatrace-sdk/)'],
};
