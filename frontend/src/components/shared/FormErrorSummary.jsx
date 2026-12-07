export function FormErrorSummary({ show }) {
  if (!show) return null
  return (
    <p role="alert" className="border-l-4 border-l-danger bg-white p-3">
      Vérifiez les informations saisies.
    </p>
  )
}
