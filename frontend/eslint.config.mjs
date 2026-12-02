import boundaries from 'eslint-plugin-boundaries'
import prettier from 'eslint-config-prettier'
import withNuxt from './.nuxt/eslint.config.mjs'

const noCommentsPlugin = {
  rules: {
    'no-comments': {
      meta: {
        type: 'problem',
        schema: [],
      },
      create(context) {
        return {
          Program() {
            const sourceCode = context.sourceCode
            for (const comment of sourceCode.getAllComments()) {
              context.report({
                loc: comment.loc,
                message: 'Comments are forbidden in this codebase.',
              })
            }
            const templateBody = sourceCode.ast.templateBody
            if (templateBody && Array.isArray(templateBody.comments)) {
              for (const comment of templateBody.comments) {
                context.report({
                  loc: comment.loc,
                  message: 'HTML comments are forbidden in this codebase.',
                })
              }
            }
          },
        }
      },
    },
  },
}

const fsdTarget = (types) => types.map((type) => ({ to: { element: { type } } }))

export default withNuxt(
  {
    plugins: {
      boundaries,
      local: noCommentsPlugin,
    },
    settings: {
      'boundaries/elements': [
        { type: 'app', pattern: 'src/app/**' },
        { type: 'pages', pattern: 'src/pages/*' },
        { type: 'widgets', pattern: 'src/widgets/*' },
        { type: 'features', pattern: 'src/features/*' },
        { type: 'entities', pattern: 'src/entities/*' },
        { type: 'shared', pattern: 'src/shared/**' },
      ],
      'boundaries/include': ['src/**/*'],
    },
    rules: {
      'local/no-comments': 'error',
      'vue/no-multiple-template-root': 'off',
      'vue/comment-directive': 'off',
      'boundaries/dependencies': [
        'error',
        {
          default: 'disallow',
          policies: [
            {
              from: { element: { type: 'app' } },
              allow: fsdTarget(['app', 'pages', 'widgets', 'features', 'entities', 'shared']),
            },
            {
              from: { element: { type: 'pages' } },
              allow: fsdTarget(['widgets', 'features', 'entities', 'shared']),
            },
            {
              from: { element: { type: 'widgets' } },
              allow: fsdTarget(['features', 'entities', 'shared']),
            },
            {
              from: { element: { type: 'features' } },
              allow: fsdTarget(['entities', 'shared']),
            },
            {
              from: { element: { type: 'entities' } },
              allow: fsdTarget(['shared']),
            },
            {
              from: { element: { type: 'shared' } },
              allow: fsdTarget(['shared']),
            },
          ],
        },
      ],
    },
  },
  prettier,
)
