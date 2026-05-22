const SUPABASE_URL = "https://bewicfbbxheazgzurrip.supabase.co"
const SUPABASE_KEY = "sb_publishable_KmxSuF-ftHfhkEk6WpVpgw_CgpFrdLO"

const client = supabase.createClient(
    SUPABASE_URL,
    SUPABASE_KEY
)

async function signUp() {

    const email = document.getElementById("email")
    const username = document.getElementById("username")
    const password = document.getElementById("password")

    const { data, error } = await client.auth.signUp({
        email: email.value,
        password: password.value
    })

    if (error) {
        console.log(error)
        alert(error.message)
        return
    }

    const { error: profileError } = await client
        .from("profiles")
        .insert({
            id: data.user.id,
            username: username.value
        })

    if (profileError) {
        console.log(profileError)
        alert(profileError.message)
        return
    }

    alert("Signup Successful!")
}

async function login() {

    const email = document.getElementById("email")
    const password = document.getElementById("password")

    const { error } = await client.auth.signInWithPassword({
        email: email.value,
        password: password.value
    })

    if (error) {
        console.log(error)
        alert(error.message)
    }
    else {
        alert("Login Successful!")
        window.location.href = "student.html"
    }
}