import globals from 'globals'
import react from 'eslint-plugin-react'
import hooks from 'eslint-plugin-react-hooks'

export default [{
  files: ['src/**/*.{js,jsx}'],
  languageOptions: { globals: globals.browser, parserOptions: { ecmaFeatures: { jsx: true } } },
  plugins: { react, 'react-hooks': hooks },
  rules: { 'no-unused-vars': 'error', 'react/jsx-uses-vars': 'error', ...hooks.configs.recommended.rules },
}]
